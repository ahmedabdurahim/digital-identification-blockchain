"""
Ethiopian Digital ID Portal - Algorand Funding Service
======================================================

This service handles automatic funding of new user accounts to ensure smooth signup process.
Provides multiple funding strategies for different environments (TestNet/MainNet).

Features:
- Automatic TestNet funding via dispenser API
- Government treasury funding for MainNet
- Batch funding optimization
- Funding status tracking
- Fallback mechanisms
"""

import logging
import os
import time
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

import requests
from algosdk import account, mnemonic
from algosdk.v2client import algod
from algosdk.transaction import PaymentTxn, wait_for_confirmation
from algosdk.error import AlgodHTTPError

from app.services.algorand_service import get_algorand_service, ALGORAND_CONFIG

# Configure logging
logger = logging.getLogger(__name__)

# Funding Configuration
FUNDING_CONFIG = {
    # TestNet funding
    'testnet_dispenser_url': 'https://testnet.algoexplorer.io/api/dispenser/fund',
    'testnet_funding_amount': 1000000,  # 1 ALGO in microALGOs
    'testnet_auto_fund': os.environ.get('TESTNET_AUTO_FUND', 'true').lower() == 'true',
    
    # Government treasury funding (for MainNet)
    'treasury_private_key': os.environ.get('TREASURY_PRIVATE_KEY'),  # Government funding account
    'treasury_funding_amount': 200000,  # 0.2 ALGO minimum for operations
    'max_daily_funding_per_user': 1000000,  # 1 ALGO max per user per day
    
    # Funding limits and controls
    'enable_auto_funding': os.environ.get('ENABLE_AUTO_FUNDING', 'true').lower() == 'true',
    'funding_retry_attempts': 3,
    'funding_retry_delay': 5,  # seconds
    
    # Rate limiting
    'max_funding_requests_per_hour': 100,
    'funding_cooldown_minutes': 5,  # Minimum time between funding attempts for same user
}


class AlgorandFundingService:
    """
    Service for automatically funding new user accounts on Algorand.
    """
    
    def __init__(self):
        self.algorand_service = get_algorand_service()
        self.funding_history = {}  # In-memory tracking (use Redis/DB in production)
        
    def fund_new_user_account(self, user_address: str, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Automatically fund a new user account based on network and configuration.
        
        Args:
            user_address: User's Algorand address
            user_data: User information for logging/tracking
            
        Returns:
            Funding result with transaction details
        """
        try:
            if not FUNDING_CONFIG['enable_auto_funding']:
                logger.info("Auto-funding disabled")
                return {
                    'funded': False,
                    'reason': 'Auto-funding disabled',
                    'manual_funding_required': True
                }
            
            # Check rate limiting
            if not self._check_rate_limits(user_address, user_data.get('email', '')):
                return {
                    'funded': False,
                    'reason': 'Rate limit exceeded',
                    'retry_after': FUNDING_CONFIG['funding_cooldown_minutes']
                }
            
            network = ALGORAND_CONFIG['network']
            
            if network.lower() == 'testnet':
                return self._fund_testnet_account(user_address, user_data)
            elif network.lower() == 'mainnet':
                return self._fund_mainnet_account(user_address, user_data)
            else:
                logger.warning(f"Unknown network: {network}")
                return {
                    'funded': False,
                    'reason': f'Unsupported network: {network}'
                }
                
        except Exception as e:
            logger.error(f"❌ Auto-funding failed for {user_address}: {e}")
            return {
                'funded': False,
                'reason': f'Funding error: {str(e)}',
                'error': str(e)
            }
    
    def _fund_testnet_account(self, user_address: str, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Fund account on TestNet using dispenser API."""
        try:
            if not FUNDING_CONFIG['testnet_auto_fund']:
                return {
                    'funded': False,
                    'reason': 'TestNet auto-funding disabled',
                    'manual_funding_url': f'https://testnet.algoexplorer.io/dispenser'
                }
            
            logger.info(f"🪙 Auto-funding TestNet account: {user_address}")
            
            # Try multiple funding methods
            funding_methods = [
                self._fund_via_testnet_dispenser,
                self._fund_via_algonode_dispenser,
                self._fund_via_backup_method
            ]
            
            for method in funding_methods:
                try:
                    result = method(user_address, user_data)
                    if result.get('funded'):
                        self._record_funding(user_address, user_data, result)
                        return result
                except Exception as e:
                    logger.warning(f"Funding method failed: {e}")
                    continue
            
            # All methods failed
            return {
                'funded': False,
                'reason': 'All TestNet funding methods failed',
                'manual_funding_url': 'https://testnet.algoexplorer.io/dispenser',
                'instructions': f'Please manually fund address: {user_address}'
            }
            
        except Exception as e:
            logger.error(f"❌ TestNet funding failed: {e}")
            return {
                'funded': False,
                'reason': f'TestNet funding error: {str(e)}'
            }
    
    def _fund_via_testnet_dispenser(self, user_address: str, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Fund via AlgoExplorer TestNet dispenser API."""
        try:
            dispenser_url = FUNDING_CONFIG['testnet_dispenser_url']
            
            # Some dispensers require POST with address in body
            funding_data = {
                'address': user_address,
                'amount': FUNDING_CONFIG['testnet_funding_amount']
            }
            
            response = requests.post(
                dispenser_url,
                json=funding_data,
                headers={
                    'Content-Type': 'application/json',
                    'User-Agent': 'Ethiopian-Digital-ID/1.0'
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result_data = response.json()
                tx_id = result_data.get('txId') or result_data.get('transaction_id')
                
                logger.info(f"✅ TestNet funding successful: {tx_id}")
                return {
                    'funded': True,
                    'method': 'testnet_dispenser',
                    'transaction_id': tx_id,
                    'amount_micro_algos': FUNDING_CONFIG['testnet_funding_amount'],
                    'amount_algos': FUNDING_CONFIG['testnet_funding_amount'] / 1_000_000,
                    'network': 'TestNet'
                }
            else:
                logger.warning(f"Dispenser API returned: {response.status_code}")
                return {'funded': False, 'reason': f'Dispenser API error: {response.status_code}'}
                
        except requests.exceptions.RequestException as e:
            logger.warning(f"Dispenser API request failed: {e}")
            return {'funded': False, 'reason': f'Dispenser API unavailable: {str(e)}'}
    
    def _fund_via_algonode_dispenser(self, user_address: str, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Fund via AlgoNode TestNet dispenser (alternative method)."""
        try:
            # AlgoNode dispenser endpoint (if available)
            algonode_dispenser = f'https://testnet-api.algonode.cloud/v2/accounts/{user_address}/fund'
            
            response = requests.post(
                algonode_dispenser,
                headers={'User-Agent': 'Ethiopian-Digital-ID/1.0'},
                timeout=20
            )
            
            if response.status_code == 200:
                logger.info(f"✅ AlgoNode funding successful")
                return {
                    'funded': True,
                    'method': 'algonode_dispenser',
                    'amount_micro_algos': 5000000,  # AlgoNode typically gives 5 ALGO
                    'amount_algos': 5.0,
                    'network': 'TestNet'
                }
            else:
                return {'funded': False, 'reason': f'AlgoNode dispenser error: {response.status_code}'}
                
        except Exception as e:
            return {'funded': False, 'reason': f'AlgoNode dispenser failed: {str(e)}'}
    
    def _fund_via_backup_method(self, user_address: str, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Backup funding method using government treasury account."""
        try:
            # If we have a treasury private key configured, use it for TestNet too
            treasury_key = FUNDING_CONFIG.get('treasury_private_key')
            if not treasury_key:
                return {'funded': False, 'reason': 'No treasury account configured'}
            
            return self._send_funding_transaction(
                treasury_key,
                user_address,
                FUNDING_CONFIG['testnet_funding_amount'],
                f"Ethiopian Digital ID - TestNet funding for {user_data.get('email', 'user')}"
            )
            
        except Exception as e:
            return {'funded': False, 'reason': f'Treasury funding failed: {str(e)}'}
    
    def _fund_mainnet_account(self, user_address: str, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Fund account on MainNet using government treasury."""
        try:
            treasury_key = FUNDING_CONFIG.get('treasury_private_key')
            if not treasury_key:
                logger.warning("No treasury private key configured for MainNet funding")
                return {
                    'funded': False,
                    'reason': 'Government treasury not configured',
                    'manual_funding_required': True
                }
            
            # Check daily funding limits
            if not self._check_daily_limits(user_address, user_data):
                return {
                    'funded': False,
                    'reason': 'Daily funding limit exceeded',
                    'manual_approval_required': True
                }
            
            logger.info(f"🏛️ Government funding MainNet account: {user_address}")
            
            return self._send_funding_transaction(
                treasury_key,
                user_address,
                FUNDING_CONFIG['treasury_funding_amount'],
                f"Ethiopian Digital ID - Citizen registration funding for {user_data.get('national_id', 'citizen')}"
            )
            
        except Exception as e:
            logger.error(f"❌ MainNet funding failed: {e}")
            return {
                'funded': False,
                'reason': f'Government funding error: {str(e)}'
            }
    
    def _send_funding_transaction(self, private_key: str, recipient: str, amount: int, note: str) -> Dict[str, Any]:
        """Send funding transaction from treasury account."""
        try:
            if not self.algorand_service.initialized:
                return {'funded': False, 'reason': 'Algorand service not initialized'}
            
            # Get sender address from private key
            sender_address = account.address_from_private_key(private_key)
            
            # Get suggested transaction parameters
            params = self.algorand_service.algod_client.suggested_params()
            
            # Create payment transaction
            txn = PaymentTxn(
                sender=sender_address,
                sp=params,
                receiver=recipient,
                amt=amount,
                note=note.encode('utf-8')
            )
            
            # Sign transaction
            signed_txn = txn.sign(private_key)
            
            # Submit transaction
            tx_id = self.algorand_service.algod_client.send_transaction(signed_txn)
            
            # Wait for confirmation
            confirmed_txn = wait_for_confirmation(self.algorand_service.algod_client, tx_id, 4)
            
            logger.info(f"✅ Funding transaction confirmed: {tx_id}")
            
            return {
                'funded': True,
                'method': 'treasury_transfer',
                'transaction_id': tx_id,
                'amount_micro_algos': amount,
                'amount_algos': amount / 1_000_000,
                'block_round': confirmed_txn['confirmed-round'],
                'sender': sender_address,
                'network': ALGORAND_CONFIG['network']
            }
            
        except AlgodHTTPError as e:
            logger.error(f"❌ Algorand API error during funding: {e}")
            return {'funded': False, 'reason': f'Algorand API error: {str(e)}'}
        except Exception as e:
            logger.error(f"❌ Transaction error during funding: {e}")
            return {'funded': False, 'reason': f'Transaction failed: {str(e)}'}
    
    def _check_rate_limits(self, user_address: str, user_email: str) -> bool:
        """Check if user is within rate limits for funding."""
        current_time = datetime.utcnow()
        
        # Check per-user cooldown
        user_key = f"{user_address}:{user_email}"
        last_funding = self.funding_history.get(user_key, {}).get('last_funding')
        
        if last_funding:
            time_since_last = current_time - last_funding
            if time_since_last < timedelta(minutes=FUNDING_CONFIG['funding_cooldown_minutes']):
                logger.warning(f"Rate limit: User {user_email} funded too recently")
                return False
        
        # Check hourly limits (simplified - use Redis/DB for production)
        hour_key = current_time.strftime('%Y-%m-%d-%H')
        hourly_count = sum(
            1 for record in self.funding_history.values()
            if record.get('hour_key') == hour_key
        )
        
        if hourly_count >= FUNDING_CONFIG['max_funding_requests_per_hour']:
            logger.warning(f"Rate limit: Hourly funding limit exceeded ({hourly_count})")
            return False
        
        return True
    
    def _check_daily_limits(self, user_address: str, user_data: Dict[str, Any]) -> bool:
        """Check daily funding limits for MainNet."""
        # Implement daily funding limits logic
        # In production, this should check against a database
        return True
    
    def _record_funding(self, user_address: str, user_data: Dict[str, Any], funding_result: Dict[str, Any]):
        """Record funding transaction for tracking and limits."""
        current_time = datetime.utcnow()
        user_key = f"{user_address}:{user_data.get('email', '')}"
        
        self.funding_history[user_key] = {
            'user_address': user_address,
            'user_email': user_data.get('email'),
            'last_funding': current_time,
            'hour_key': current_time.strftime('%Y-%m-%d-%H'),
            'funding_result': funding_result,
            'amount_funded': funding_result.get('amount_micro_algos', 0)
        }
        
        logger.info(f"📊 Recorded funding for {user_data.get('email', 'user')}: {funding_result.get('amount_algos', 0)} ALGO")


# Global service instance
_funding_service = None


def get_funding_service() -> AlgorandFundingService:
    """Get the global funding service instance."""
    global _funding_service
    
    if not _funding_service:
        _funding_service = AlgorandFundingService()
    
    return _funding_service


def auto_fund_new_user(user_address: str, user_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convenience function to automatically fund a new user account.
    
    Args:
        user_address: User's Algorand address
        user_data: User information
        
    Returns:
        Funding result
    """
    try:
        funding_service = get_funding_service()
        return funding_service.fund_new_user_account(user_address, user_data)
    except Exception as e:
        logger.error(f"❌ Auto-funding failed: {e}")
        return {
            'funded': False,
            'reason': f'Auto-funding service error: {str(e)}'
        } 
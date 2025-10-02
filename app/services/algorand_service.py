"""
Ethiopian Digital ID Portal - Algorand Blockchain Service
=========================================================

This service handles all Algorand blockchain operations for the Ethiopian National Digital ID system:
- Account generation for new users
- Identity hash storage on Algorand blockchain
- Transaction verification and audit trails
- Integration with Algorand TestNet/MainNet

Features:
- Automatic Algorand account creation
- On-chain identity hash storage
- Public API integration (no local nodes required)
- Fallback handling for network issues
- Production-ready configuration management
"""

import hashlib
import json
import logging
import os
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

from algosdk import account, mnemonic
from algosdk.v2client import algod
from algosdk.transaction import PaymentTxn, wait_for_confirmation
from algosdk.error import AlgodHTTPError
import base64

# Configure logging
logger = logging.getLogger(__name__)

# Algorand Configuration
ALGORAND_CONFIG = {
    # Default to Algorand TestNet
    'algod_address': os.environ.get('ALGOD_API_URL', 'https://testnet-api.algonode.cloud'),
    'algod_token': os.environ.get('ALGOD_API_TOKEN', ''),  # Many public nodes don't require tokens
    'network': os.environ.get('ALGORAND_NETWORK', 'TestNet'),
    'min_balance_micro_algos': 100000,  # 0.1 ALGO minimum balance
    'transaction_fee_micro_algos': 1000,  # Standard transaction fee
    'note_max_size': 1024,  # Maximum note size in bytes
}

# Global state
_algorand_client = None


class AlgorandError(Exception):
    """Custom exception for Algorand operations."""
    pass


class EthiopianAlgorandService:
    """
    Ethiopian Digital ID Algorand Service
    
    Manages all Algorand blockchain operations for the Ethiopian National Digital ID system.
    Provides high-level methods for account creation, identity storage, and verification.
    """
    
    def __init__(self):
        self.algod_client = None
        self.initialized = False
        self.network_status = None
        
    def initialize(self) -> bool:
        """Initialize the Algorand client and check network connectivity."""
        try:
            logger.info("🇪🇹 Initializing Ethiopian Algorand Service...")
            
            # Create Algorand client
            self.algod_client = algod.AlgodClient(
                ALGORAND_CONFIG['algod_token'],
                ALGORAND_CONFIG['algod_address']
            )
            
            # Test connectivity
            self.network_status = self._check_network_status()
            if not self.network_status['connected']:
                logger.warning("⚠️ Algorand network not accessible - running in offline mode")
                return False
            
            self.initialized = True
            logger.info(f"✅ Connected to Algorand {ALGORAND_CONFIG['network']}")
            logger.info(f"📊 Network: {self.network_status['genesis_id'][:8]}...")
            logger.info(f"🔗 Latest Round: {self.network_status['last_round']}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Algorand service: {e}")
            return False
    
    def _check_network_status(self) -> Dict[str, Any]:
        """Check Algorand network status and connectivity."""
        try:
            status = self.algod_client.status()
            
            # Handle different API response formats
            genesis_id = status.get('genesis-id') or status.get('genesis_id') or 'unknown'
            genesis_hash = status.get('genesis-hash-b64') or status.get('genesis_hash_b64') or 'unknown'
            last_round = status.get('last-round') or status.get('last_round') or 0
            
            return {
                'connected': True,
                'last_round': last_round,
                'genesis_id': genesis_id,
                'genesis_hash': genesis_hash,
                'network': ALGORAND_CONFIG['network']
            }
        except Exception as e:
            logger.error(f"❌ Network status check failed: {e}")
            return {'connected': False, 'error': str(e)}
    
    def create_user_account(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new Algorand account for a user.
        
        Args:
            user_data: User information dictionary
            
        Returns:
            Dictionary containing account details
        """
        try:
            logger.info(f"🆔 Creating Algorand account for user: {user_data.get('email', 'unknown')}")
            
            # Generate new account
            private_key, address = account.generate_account()
            
            # Generate mnemonic for backup (optional)
            account_mnemonic = mnemonic.from_private_key(private_key)
            
            # Create account info
            account_info = {
                'address': address,
                'private_key': private_key,  # Store securely - consider encryption
                'mnemonic': account_mnemonic,
                'created_at': datetime.utcnow().isoformat(),
                'network': ALGORAND_CONFIG['network'],
                'balance_micro_algos': 0,
                'min_balance_micro_algos': ALGORAND_CONFIG['min_balance_micro_algos']
            }
            
            # Check account balance if network is available
            if self.initialized and self.network_status['connected']:
                try:
                    account_balance = self.algod_client.account_info(address)
                    account_info['balance_micro_algos'] = account_balance['amount']
                except:
                    # Account doesn't exist yet (0 balance)
                    pass
            
            logger.info(f"✅ Created Algorand account: {address}")
            return account_info
            
        except Exception as e:
            logger.error(f"❌ Failed to create user account: {e}")
            raise AlgorandError(f"Account creation failed: {e}")
    
    def store_identity_hash(self, user_address: str, private_key: str, identity_data: Dict[str, Any]) -> Optional[str]:
        """
        Store a hash of user identity data on the Algorand blockchain.
        
        Args:
            user_address: User's Algorand address
            private_key: User's private key for signing
            identity_data: Identity data to hash and store
            
        Returns:
            Transaction ID if successful, None if failed
        """
        try:
            if not self.initialized or not self.network_status['connected']:
                logger.warning("⚠️ Algorand network not available - cannot store identity hash")
                return None
            
            logger.info(f"📝 Storing identity hash for address: {user_address}")
            
            # Create identity hash
            identity_hash = self._create_identity_hash(identity_data)
            
            # Prepare transaction note
            note_data = {
                'type': 'ethiopian_digital_id',
                'version': '1.0',
                'identity_hash': identity_hash,
                'timestamp': datetime.utcnow().isoformat(),
                'issuer': 'Ethiopian Government'
            }
            note_json = json.dumps(note_data, separators=(',', ':'))
            note_bytes = note_json.encode('utf-8')
            
            # Check note size
            if len(note_bytes) > ALGORAND_CONFIG['note_max_size']:
                raise AlgorandError(f"Note too large: {len(note_bytes)} bytes")
            
            # Get suggested transaction parameters
            params = self.algod_client.suggested_params()
            
            # Create transaction (send 0 ALGO to self with note)
            txn = PaymentTxn(
                sender=user_address,
                sp=params,
                receiver=user_address,  # Send to self
                amt=0,  # 0 ALGO transfer
                note=note_bytes
            )
            
            # Sign transaction
            signed_txn = txn.sign(private_key)
            
            # Submit transaction
            txid = self.algod_client.send_transaction(signed_txn)
            
            # Wait for confirmation
            confirmed_txn = wait_for_confirmation(self.algod_client, txid, 4)
            
            logger.info(f"✅ Identity hash stored on blockchain: {txid}")
            logger.info(f"🔗 Block: {confirmed_txn['confirmed-round']}")
            
            return txid
            
        except AlgodHTTPError as e:
            logger.error(f"❌ Algorand API error: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Failed to store identity hash: {e}")
            return None
    
    def _create_identity_hash(self, identity_data: Dict[str, Any]) -> str:
        """Create a secure hash of identity data."""
        # Extract key identity fields
        identity_fields = {
            'first_name': identity_data.get('first_name', ''),
            'middle_name': identity_data.get('middle_name', ''),
            'last_name': identity_data.get('last_name', ''),
            'date_of_birth': identity_data.get('date_of_birth', ''),
            'nationality': identity_data.get('nationality', ''),
            'email': identity_data.get('email', ''),
            'face_hash': identity_data.get('face_hash', ''),
            'national_id': identity_data.get('national_id', '')
        }
        
        # Create deterministic JSON string
        identity_json = json.dumps(identity_fields, sort_keys=True, separators=(',', ':'))
        
        # Create SHA-256 hash
        hash_object = hashlib.sha256(identity_json.encode('utf-8'))
        return hash_object.hexdigest()
    
    def verify_identity_transaction(self, txid: str) -> Dict[str, Any]:
        """
        Verify an identity transaction on the blockchain.
        
        Args:
            txid: Transaction ID to verify
            
        Returns:
            Verification result
        """
        try:
            if not self.initialized or not self.network_status['connected']:
                return {'verified': False, 'error': 'Network not available'}
            
            logger.info(f"🔍 Verifying transaction: {txid}")
            
            # Get transaction info
            txn_info = self.algod_client.pending_transaction_info(txid)
            
            if not txn_info.get('confirmed-round'):
                # Try to get from confirmed transactions
                txn_info = self.algod_client.transaction_info(txid)
            
            # Parse note data
            note_b64 = txn_info.get('txn', {}).get('note')
            if not note_b64:
                return {'verified': False, 'error': 'No note data found'}
            
            note_bytes = base64.b64decode(note_b64)
            note_data = json.loads(note_bytes.decode('utf-8'))
            
            # Verify it's an Ethiopian Digital ID transaction
            if note_data.get('type') != 'ethiopian_digital_id':
                return {'verified': False, 'error': 'Not an Ethiopian Digital ID transaction'}
            
            result = {
                'verified': True,
                'transaction_id': txid,
                'block_round': txn_info.get('confirmed-round'),
                'sender': txn_info.get('txn', {}).get('snd'),
                'identity_hash': note_data.get('identity_hash'),
                'timestamp': note_data.get('timestamp'),
                'issuer': note_data.get('issuer'),
                'version': note_data.get('version')
            }
            
            logger.info(f"✅ Transaction verified: {txid}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to verify transaction: {e}")
            return {'verified': False, 'error': str(e)}
    
    def get_account_balance(self, address: str) -> Dict[str, Any]:
        """Get account balance and info."""
        try:
            if not self.initialized or not self.network_status['connected']:
                return {'error': 'Network not available'}
            
            account_info = self.algod_client.account_info(address)
            return {
                'address': address,
                'balance_micro_algos': account_info['amount'],
                'balance_algos': account_info['amount'] / 1_000_000,
                'min_balance_micro_algos': account_info['min-balance'],
                'status': account_info['status']
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to get account balance: {e}")
            return {'error': str(e)}
    
    def get_status(self) -> Dict[str, Any]:
        """Get the current status of the Algorand service."""
        status = {
            'initialized': self.initialized,
            'network': ALGORAND_CONFIG['network'],
            'algod_address': ALGORAND_CONFIG['algod_address'],
            'network_status': self.network_status
        }
        
        if self.initialized and self.network_status and self.network_status['connected']:
            try:
                # Get latest network status
                current_status = self.algod_client.status()
                status['current_round'] = current_status['last-round']
                status['network_healthy'] = True
            except:
                status['network_healthy'] = False
        
        return status


# Global service instance
_algorand_service = None


def get_algorand_service() -> EthiopianAlgorandService:
    """Get the global Algorand service instance, initializing if needed."""
    global _algorand_service
    
    if not _algorand_service:
        _algorand_service = EthiopianAlgorandService()
        _algorand_service.initialize()
    
    return _algorand_service


def create_user_blockchain_account(user_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convenience function to create a blockchain account for a new user.
    
    Args:
        user_data: User registration data
        
    Returns:
        Account information or error details
    """
    try:
        service = get_algorand_service()
        return service.create_user_account(user_data)
    except Exception as e:
        logger.error(f"❌ Failed to create blockchain account: {e}")
        return {'error': str(e)}


def store_user_identity_on_blockchain(user_address: str, private_key: str, identity_data: Dict[str, Any]) -> Optional[str]:
    """
    Convenience function to store user identity hash on blockchain.
    
    Args:
        user_address: User's Algorand address
        private_key: User's private key
        identity_data: Identity data to store
        
    Returns:
        Transaction ID if successful, None if failed
    """
    try:
        service = get_algorand_service()
        return service.store_identity_hash(user_address, private_key, identity_data)
    except Exception as e:
        logger.error(f"❌ Failed to store identity on blockchain: {e}")
        return None


def get_blockchain_status() -> Dict[str, Any]:
    """Get comprehensive blockchain system status."""
    try:
        service = get_algorand_service()
        return service.get_status()
    except Exception as e:
        logger.error(f"❌ Failed to get blockchain status: {e}")
        return {'error': str(e), 'initialized': False} 
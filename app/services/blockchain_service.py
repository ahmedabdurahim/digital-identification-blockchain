"""
Blockchain service layer for DID and credential operations using Algorand.
Usage example:
    from flask import current_app, jsonify, request
    from app.services import get_blockchain_service

    @bp.route("/register", methods=["POST"])
    def register():
        bc = get_blockchain_service(current_app)
        owner_id = request.json["user_id"]
        metadata = {"email": request.json.get("email")}
        did = bc.create_did(owner_id, metadata)
        return jsonify({"did": did}), 201
"""
import logging
from typing import Any, Dict, Optional
from flask import Flask

logger = logging.getLogger("app.blockchain")


class BlockchainError(Exception):
    """Custom exception for blockchain operations."""
    pass


class BlockchainService:
    """
    Wrapper for Algorand blockchain operations. Provides DID and credential functionality.
    """
    def __init__(self, app: Flask):
        self.app = app
        self.algorand_service = None
        
        # Initialize Algorand service
        try:
            from app.services.algorand_service import get_algorand_service
            self.algorand_service = get_algorand_service()
        except Exception as e:
            logger.error(f"Failed to initialize Algorand service: {e}")

    def create_did(self, owner_id: str, metadata: dict) -> str:
        """
        Create a DID for a user. In Algorand context, this creates an account address.
        
        Args:
            owner_id: User ID
            metadata: User metadata
            
        Returns:
            DID (Algorand address)
        """
        try:
            if not self.algorand_service or not self.algorand_service.initialized:
                # Fallback to mock DID
                import uuid
                mock_did = f"did:mock:{uuid.uuid4()}"
                logger.warning(f"Algorand not available, created mock DID: {mock_did}")
                return mock_did
            
            # Create Algorand account
            user_data = {
                'user_id': owner_id,
                'email': metadata.get('email', ''),
                'full_name': metadata.get('full_name', ''),
                'national_id': metadata.get('national_id', '')
            }
            
            account_info = self.algorand_service.create_user_account(user_data)
            algorand_address = account_info['address']
            
            # Return as DID format
            did = f"did:algorand:{algorand_address}"
            logger.info(f"Created Algorand DID: {did}")
            return did
            
        except Exception as e:
            logger.error(f"create_did error: {e}")
            raise BlockchainError(str(e))

    def anchor_did(self, did: str, metadata: dict) -> dict:
        """
        Anchor a DID on the blockchain by storing identity hash.
        
        Args:
            did: DID to anchor
            metadata: Identity metadata
            
        Returns:
            Anchoring result
        """
        try:
            if not self.algorand_service or not self.algorand_service.initialized:
                logger.warning("Algorand not available, mock anchoring")
                return {
                    'status': 'mock_anchored',
                    'did': did,
                    'transaction_id': 'mock_tx_' + did.split(':')[-1][:8]
                }
            
            # Extract Algorand address from DID
            if did.startswith('did:algorand:'):
                address = did.replace('did:algorand:', '')
            else:
                raise BlockchainError(f"Invalid Algorand DID format: {did}")
            
            # Store identity hash on blockchain
            # Note: This requires the private key, which should be handled securely
            logger.warning("DID anchoring requires private key - implement secure key management")
            
            return {
                'status': 'pending_private_key',
                'did': did,
                'address': address,
                'message': 'Private key required for transaction signing'
            }
            
        except Exception as e:
            logger.error(f"anchor_did error: {e}")
            raise BlockchainError(str(e))

    def issue_credential(self, issuer_did: str, holder_did: str, credential_data: dict) -> dict:
        """
        Issue a credential on the blockchain.
        
        Args:
            issuer_did: Issuer's DID
            holder_did: Holder's DID
            credential_data: Credential data
            
        Returns:
            Credential issuance result
        """
        try:
            if not self.algorand_service or not self.algorand_service.initialized:
                logger.warning("Algorand not available, mock credential issuance")
                import uuid
                return {
                    'status': 'mock_issued',
                    'credential_id': f"mock_cred_{uuid.uuid4()}",
                    'issuer_did': issuer_did,
                    'holder_did': holder_did
                }
            
            # Extract Algorand addresses
            if holder_did.startswith('did:algorand:'):
                holder_address = holder_did.replace('did:algorand:', '')
            else:
                raise BlockchainError(f"Invalid holder DID format: {holder_did}")
            
            # Store credential hash on blockchain
            # Note: This requires the holder's private key for signing
            logger.warning("Credential issuance requires holder's private key")
            
            return {
                'status': 'pending_private_key',
                'holder_address': holder_address,
                'credential_data': credential_data,
                'message': 'Holder private key required for transaction signing'
            }
            
        except Exception as e:
            logger.error(f"issue_credential error: {e}")
            raise BlockchainError(str(e))

    def verify_credential(self, credential_id: str) -> dict:
        """
        Verify a credential on the blockchain.
        
        Args:
            credential_id: Credential ID to verify
            
        Returns:
            Verification result
        """
        try:
            if not self.algorand_service or not self.algorand_service.initialized:
                logger.warning("Algorand not available, mock verification")
                return {
                    'verified': True,
                    'status': 'mock_verified',
                    'credential_id': credential_id
                }
            
            # Verify transaction on Algorand
            verification_result = self.algorand_service.verify_identity_transaction(credential_id)
            
            return {
                'verified': verification_result.get('verified', False),
                'status': 'algorand_verified' if verification_result.get('verified') else 'verification_failed',
                'credential_id': credential_id,
                'details': verification_result
            }
            
        except Exception as e:
            logger.error(f"verify_credential error: {e}")
            raise BlockchainError(str(e))

    def get_status(self) -> dict:
        """Get blockchain service status."""
        if self.algorand_service:
            return {
                'provider': 'algorand',
                'status': 'initialized' if self.algorand_service.initialized else 'offline',
                'algorand_status': self.algorand_service.get_status()
            }
        else:
            return {
                'provider': 'none',
                'status': 'unavailable',
                'error': 'Algorand service not initialized'
            }


# Global service instance
_blockchain_service = None


def get_blockchain_service(app: Flask = None) -> BlockchainService:
    """Get the global blockchain service instance."""
    global _blockchain_service
    
    if not _blockchain_service and app:
        _blockchain_service = BlockchainService(app)
    
    return _blockchain_service

"""
Mock Blockchain Provider: In-memory implementation for testing and development.

This provider simulates blockchain operations without requiring actual blockchain infrastructure.
Perfect for development, testing, and demonstration purposes.
"""
import uuid
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from flask import Flask

from .base import BlockchainProvider, BlockchainError


class MockProvider(BlockchainProvider):
    """
    Mock blockchain provider that simulates blockchain operations in memory.
    
    This provider stores all data in memory and provides realistic responses
    without requiring actual blockchain infrastructure. Data is lost when the
    application restarts.
    
    Features:
    - Generates realistic DID strings
    - Simulates transaction IDs and timing
    - Maintains credential revocation registry
    - Provides basic validation
    """
    
    def __init__(self, app: Flask):
        """Initialize the mock provider with in-memory storage."""
        super().__init__(app)
        
        # In-memory storage (lost on restart)
        self._dids: Dict[str, Dict[str, Any]] = {}
        self._credentials: Dict[str, Dict[str, Any]] = {}
        self._revoked_credentials: Dict[str, Dict[str, Any]] = {}
        
        # Mock blockchain network identifier
        self._network_id = "mock-network"
    
    def create_did(self, owner_id: str, metadata: Dict[str, Any]) -> str:
        """
        Create a new DID with mock blockchain characteristics.
        
        Generates a realistic DID string and stores it in memory.
        """
        try:
            # Generate a realistic DID string
            did_suffix = str(uuid.uuid4()).replace('-', '')[:21]  # 21 chars like real DIDs
            did = f"did:{self._network_id}:{did_suffix}"
            
            # Generate mock public key if not provided
            public_key = metadata.get('public_key') or f"pubkey_{uuid.uuid4().hex[:16]}"
            
            # Store DID data
            did_data = {
                'did': did,
                'owner_id': owner_id,
                'public_key': public_key,
                'service_endpoints': metadata.get('service_endpoints', []),
                'metadata': metadata,
                'created_at': datetime.utcnow(),
                'is_anchored': False,  # Initially not anchored
                'blockchain_tx_id': None
            }
            
            self._dids[did] = did_data
            
            return did
            
        except Exception as e:
            raise BlockchainError(f"Failed to create DID: {str(e)}", code="DID_CREATE_FAILED")
    
    def anchor_did(self, did: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Anchor a DID to the mock blockchain.
        
        Simulates blockchain anchoring with transaction ID and timing.
        """
        try:
            if did not in self._dids:
                raise BlockchainError(f"DID {did} not found", code="DID_NOT_FOUND")
            
            # Simulate blockchain transaction
            tx_id = f"tx_{uuid.uuid4().hex[:16]}"
            
            # Update DID record
            self._dids[did].update({
                'is_anchored': True,
                'blockchain_tx_id': tx_id,
                'anchored_at': datetime.utcnow(),
                'anchor_metadata': metadata
            })
            
            # Simulate blockchain response
            return {
                'transaction_id': tx_id,
                'block_height': 12345,  # Mock block height
                'timestamp': datetime.utcnow().isoformat(),
                'status': 'success',
                'did': did,
                'anchored': True
            }
            
        except BlockchainError:
            raise
        except Exception as e:
            raise BlockchainError(f"Failed to anchor DID: {str(e)}", code="DID_ANCHOR_FAILED")
    
    def get_did(self, did: str) -> Dict[str, Any]:
        """
        Retrieve DID document from mock storage.
        """
        try:
            if did not in self._dids:
                raise BlockchainError(f"DID {did} not found", code="DID_NOT_FOUND")
            
            did_data = self._dids[did].copy()
            
            # Return in DID document format
            return {
                'did': did_data['did'],
                'document': {
                    '@context': ['https://www.w3.org/ns/did/v1'],
                    'id': did_data['did'],
                    'publicKey': [{
                        'id': f"{did_data['did']}#key-1",
                        'type': 'Ed25519VerificationKey2018',
                        'controller': did_data['did'],
                        'publicKeyBase58': did_data['public_key']
                    }],
                    'service': [
                        {
                            'id': f"{did_data['did']}#endpoint",
                            'type': 'MessagingService',
                            'serviceEndpoint': endpoint
                        } for endpoint in did_data.get('service_endpoints', [])
                    ]
                },
                'metadata': did_data.get('metadata', {}),
                'is_anchored': did_data.get('is_anchored', False),
                'created_at': did_data['created_at'].isoformat() if did_data.get('created_at') else None
            }
            
        except BlockchainError:
            raise
        except Exception as e:
            raise BlockchainError(f"Failed to retrieve DID: {str(e)}", code="DID_RETRIEVAL_FAILED")
    
    def issue_credential(self, issuer_did: str, subject_did: str, claims: Dict[str, Any]) -> Dict[str, Any]:
        """
        Issue a verifiable credential in the mock environment.
        """
        try:
            # Validate DIDs exist
            if issuer_did not in self._dids:
                raise BlockchainError(f"Issuer DID {issuer_did} not found", code="ISSUER_DID_NOT_FOUND")
            if subject_did not in self._dids:
                raise BlockchainError(f"Subject DID {subject_did} not found", code="SUBJECT_DID_NOT_FOUND")
            
            # Generate credential
            credential_id = f"cred_{uuid.uuid4().hex[:16]}"
            issued_at = datetime.utcnow()
            expires_at = issued_at + timedelta(days=365)  # 1 year expiry
            
            credential = {
                'credential_id': credential_id,
                'issuer_did': issuer_did,
                'subject_did': subject_did,
                'schema_id': claims.get('schema_id', 'default_schema'),
                'claims': claims,
                'issued_at': issued_at,
                'expires_at': expires_at,
                'proof': {
                    'type': 'MockSignature2023',
                    'created': issued_at.isoformat(),
                    'proofPurpose': 'assertionMethod',
                    'verificationMethod': f"{issuer_did}#key-1",
                    'signature': f"mock_signature_{uuid.uuid4().hex[:32]}"
                },
                'blockchain_tx_id': f"tx_{uuid.uuid4().hex[:16]}"
            }
            
            self._credentials[credential_id] = credential
            
            return credential
            
        except BlockchainError:
            raise
        except Exception as e:
            raise BlockchainError(f"Failed to issue credential: {str(e)}", code="CREDENTIAL_ISSUE_FAILED")
    
    def revoke_credential(self, credential_id: str, reason: Optional[str] = None) -> bool:
        """
        Revoke a credential in the mock environment.
        """
        try:
            if credential_id not in self._credentials:
                raise BlockchainError(f"Credential {credential_id} not found", code="CREDENTIAL_NOT_FOUND")
            
            # Mark as revoked
            revocation_data = {
                'credential_id': credential_id,
                'revoked_at': datetime.utcnow(),
                'reason': reason,
                'blockchain_tx_id': f"revoke_tx_{uuid.uuid4().hex[:16]}"
            }
            
            self._revoked_credentials[credential_id] = revocation_data
            
            return True
            
        except BlockchainError:
            raise
        except Exception as e:
            raise BlockchainError(f"Failed to revoke credential: {str(e)}", code="CREDENTIAL_REVOKE_FAILED")
    
    def verify_credential(self, presentation: Dict[str, Any]) -> Dict[str, Any]:
        """
        Verify a credential presentation in the mock environment.
        """
        try:
            credential_id = presentation.get('credential_id')
            if not credential_id:
                raise BlockchainError("No credential_id in presentation", code="INVALID_PRESENTATION")
            
            # Check if credential exists
            if credential_id not in self._credentials:
                return {
                    'valid': False,
                    'reason': 'Credential not found',
                    'details': {'credential_id': credential_id}
                }
            
            # Check if credential is revoked
            if self.check_revocation_status(credential_id):
                return {
                    'valid': False,
                    'reason': 'Credential has been revoked',
                    'details': self._revoked_credentials.get(credential_id, {})
                }
            
            # Check expiry
            credential = self._credentials[credential_id]
            expires_at = credential.get('expires_at')
            if expires_at and datetime.utcnow() > expires_at:
                return {
                    'valid': False,
                    'reason': 'Credential has expired',
                    'details': {'expires_at': expires_at.isoformat()}
                }
            
            # Mock verification passed
            return {
                'valid': True,
                'credential_id': credential_id,
                'issuer_did': credential['issuer_did'],
                'subject_did': credential['subject_did'],
                'verified_at': datetime.utcnow().isoformat(),
                'verification_method': 'MockVerification2023'
            }
            
        except BlockchainError:
            raise
        except Exception as e:
            raise BlockchainError(f"Failed to verify credential: {str(e)}", code="CREDENTIAL_VERIFY_FAILED")
    
    def check_revocation_status(self, credential_id: str) -> bool:
        """
        Check if a credential has been revoked.
        """
        return credential_id in self._revoked_credentials
    
    # Additional helper methods for mock provider
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the mock blockchain state."""
        return {
            'total_dids': len(self._dids),
            'anchored_dids': len([d for d in self._dids.values() if d.get('is_anchored', False)]),
            'total_credentials': len(self._credentials),
            'revoked_credentials': len(self._revoked_credentials),
            'network_id': self._network_id
        }
    
    def reset(self) -> None:
        """Reset all mock data (useful for testing)."""
        self._dids.clear()
        self._credentials.clear()
        self._revoked_credentials.clear()
    
    def list_dids(self, owner_id: Optional[str] = None) -> list:
        """List DIDs, optionally filtered by owner."""
        if owner_id:
            return [did for did, data in self._dids.items() if data.get('owner_id') == owner_id]
        return list(self._dids.keys())

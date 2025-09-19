"""
Blockchain Models: Data structures for DID and Credential records.

These models represent the structure of data stored on the blockchain
and in the local MongoDB database for caching/indexing purposes.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, Optional, List


@dataclass
class DIDRecord:
    """
    Represents a Decentralized Identifier (DID) record.
    
    This model represents both the blockchain state and local cache.
    For Indy/Aries implementation, this will map to DID documents.
    """
    did: str  # The actual DID string (e.g., "did:indy:sovrin:123...")
    owner_id: str  # Internal user ID who owns this DID
    public_key: Optional[str] = None  # Public key associated with DID
    service_endpoints: List[str] = field(default_factory=list)  # Service endpoints
    metadata: Dict[str, Any] = field(default_factory=dict)  # Additional metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    is_anchored: bool = False  # Whether DID is anchored on blockchain
    blockchain_tx_id: Optional[str] = None  # Transaction ID on blockchain
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB storage."""
        return {
            'did': self.did,
            'owner_id': self.owner_id,
            'public_key': self.public_key,
            'service_endpoints': self.service_endpoints,
            'metadata': self.metadata,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'is_anchored': self.is_anchored,
            'blockchain_tx_id': self.blockchain_tx_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DIDRecord':
        """Create DIDRecord from dictionary."""
        return cls(**data)


@dataclass
class CredentialRecord:
    """
    Represents a Verifiable Credential record.
    
    This model represents both issued credentials and their revocation status.
    For Indy/Aries implementation, this will map to credential definitions and schemas.
    """
    credential_id: str  # Unique credential identifier
    issuer_did: str  # DID of the credential issuer
    subject_did: str  # DID of the credential subject
    schema_id: str  # Schema used for this credential
    credential_definition_id: Optional[str] = None  # Credential definition ID (Indy)
    claims: Dict[str, Any] = field(default_factory=dict)  # Credential claims/attributes
    proof: Optional[Dict[str, Any]] = None  # Cryptographic proof
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None  # Expiration date
    is_revoked: bool = False  # Revocation status
    revoked_at: Optional[datetime] = None  # When credential was revoked
    revocation_reason: Optional[str] = None  # Reason for revocation
    blockchain_tx_id: Optional[str] = None  # Transaction ID on blockchain
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB storage."""
        return {
            'credential_id': self.credential_id,
            'issuer_did': self.issuer_did,
            'subject_did': self.subject_did,
            'schema_id': self.schema_id,
            'credential_definition_id': self.credential_definition_id,
            'claims': self.claims,
            'proof': self.proof,
            'created_at': self.created_at,
            'expires_at': self.expires_at,
            'is_revoked': self.is_revoked,
            'revoked_at': self.revoked_at,
            'revocation_reason': self.revocation_reason,
            'blockchain_tx_id': self.blockchain_tx_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CredentialRecord':
        """Create CredentialRecord from dictionary."""
        return cls(**data)
    
    def revoke(self, reason: Optional[str] = None) -> None:
        """Mark credential as revoked."""
        self.is_revoked = True
        self.revoked_at = datetime.utcnow()
        self.revocation_reason = reason

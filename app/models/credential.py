"""
Verifiable Credential Models: Data structures for verifiable credentials.

This module defines the data models and operations for verifiable credentials
in the digital identity platform, supporting credential issuance, verification,
and revocation.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from bson.objectid import ObjectId


@dataclass
class VerifiableCredential:
    """
    Data model for verifiable credentials.
    
    Represents a verifiable credential that can be issued to a DID holder,
    verified by third parties, and revoked if necessary.
    """
    credential_id: str
    holder_did: str
    issuer_did: str
    credential_type: str
    credential_data: Dict[str, Any]
    issue_date: datetime = field(default_factory=datetime.utcnow)
    expiry_date: Optional[datetime] = None
    is_revoked: bool = False
    verification_history: List[Dict[str, Any]] = field(default_factory=list)
    
    def __post_init__(self):
        """Post-initialization validation."""
        if isinstance(self.issue_date, str):
            self.issue_date = datetime.fromisoformat(self.issue_date)
        
        if isinstance(self.expiry_date, str):
            self.expiry_date = datetime.fromisoformat(self.expiry_date)
    
    def is_valid(self) -> bool:
        """
        Check if the credential is currently valid.
        
        Returns:
            bool: True if credential is valid (not revoked and not expired)
        """
        if self.is_revoked:
            return False
        
        if self.expiry_date and datetime.utcnow() > self.expiry_date:
            return False
        
        return True
    
    def days_until_expiry(self) -> Optional[int]:
        """
        Calculate days until credential expires.
        
        Returns:
            int: Days until expiry, or None if no expiry date
        """
        if not self.expiry_date:
            return None
        
        delta = self.expiry_date - datetime.utcnow()
        return max(0, delta.days)
    
    def add_verification(self, verifier_did: str, verification_result: bool, 
                        verification_method: str = "digital_signature") -> None:
        """
        Add a verification record to the credential.
        
        Args:
            verifier_did: DID of the entity that verified the credential
            verification_result: Whether verification was successful
            verification_method: Method used for verification
        """
        verification_entry = {
            'verifier_did': verifier_did,
            'verified_at': datetime.utcnow(),
            'verification_result': verification_result,
            'verification_method': verification_method
        }
        
        self.verification_history.append(verification_entry)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert credential to dictionary format."""
        return {
            'credential_id': self.credential_id,
            'holder_did': self.holder_did,
            'issuer_did': self.issuer_did,
            'credential_type': self.credential_type,
            'credential_data': self.credential_data,
            'issue_date': self.issue_date,
            'expiry_date': self.expiry_date,
            'is_revoked': self.is_revoked,
            'verification_history': self.verification_history
        }


class CredentialService:
    """Service for managing verifiable credentials."""
    
    def __init__(self):
        """Initialize the credential service."""
        from app.extensions import mongo
        self.collection = mongo.db.credentials
    
    def get_user_credentials(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all credentials for a user."""
        try:
            user_object_id = ObjectId(user_id)
            credentials = list(self.collection.find({'holder_id': user_object_id}))
            return credentials
        except Exception:
            return []
    
    def get_user_credentials_summary(self, user_id: str) -> Dict[str, Any]:
        """Get credential summary for a user."""
        try:
            credentials = self.get_user_credentials(user_id)
            active_count = len([c for c in credentials if not c.get('is_revoked', False)])
            return {
                'total_count': len(credentials),
                'active_count': active_count,
                'revoked_count': len(credentials) - active_count
            }
        except Exception:
            return {
                'total_count': 0,
                'active_count': 0,
                'revoked_count': 0
            }

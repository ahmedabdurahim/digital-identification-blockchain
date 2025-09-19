"""
Credential Service: Verifiable credential issuance, verification, and management.

This service provides comprehensive credential management including:
- Issuing verifiable credentials linked to DIDs
- Storing credentials on blockchain and MongoDB
- Verifying credential authenticity and validity
- Revoking credentials when necessary
- Managing credential schemas and types
"""
import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from flask import current_app

from app.extensions import mongo
from app.blockchain.models import CredentialRecord
from app.services.blockchain_service import get_blockchain_service, BlockchainError
from app.models.user import UserService

logger = logging.getLogger(__name__)


class CredentialType:
    """Standard credential types supported by the platform."""
    
    # Identity Credentials
    IDENTITY = "identity_credential"
    CITIZENSHIP = "citizenship_credential"
    NATIONAL_ID = "national_id_credential"
    
    # Educational Credentials
    EDUCATION = "education_credential"
    DIPLOMA = "diploma_credential"
    CERTIFICATE = "certificate_credential"
    
    # Professional Credentials
    LICENSE = "professional_license"
    CERTIFICATION = "professional_certification"
    EMPLOYMENT = "employment_credential"
    
    # Government Credentials
    PERMIT = "government_permit"
    CLEARANCE = "security_clearance"
    TAX_CLEARANCE = "tax_clearance"
    
    # Health Credentials
    VACCINATION = "vaccination_credential"
    MEDICAL_RECORD = "medical_record"
    
    # Financial Credentials
    BANK_ACCOUNT = "bank_account_verification"
    CREDIT_SCORE = "credit_score_credential"
    
    @classmethod
    def get_all_types(cls) -> List[str]:
        """Get all available credential types."""
        return [
            cls.IDENTITY, cls.CITIZENSHIP, cls.NATIONAL_ID,
            cls.EDUCATION, cls.DIPLOMA, cls.CERTIFICATE,
            cls.LICENSE, cls.CERTIFICATION, cls.EMPLOYMENT,
            cls.PERMIT, cls.CLEARANCE, cls.TAX_CLEARANCE,
            cls.VACCINATION, cls.MEDICAL_RECORD,
            cls.BANK_ACCOUNT, cls.CREDIT_SCORE
        ]
    
    @classmethod
    def get_credential_schema(cls, credential_type: str) -> Dict[str, Any]:
        """Get the schema definition for a credential type."""
        schemas = {
            cls.IDENTITY: {
                "required_fields": ["first_name", "last_name", "date_of_birth", "national_id"],
                "optional_fields": ["middle_name", "gender", "place_of_birth", "photo_hash"],
                "issuer_requirements": ["government", "admin"]
            },
            cls.EDUCATION: {
                "required_fields": ["institution", "degree", "graduation_date", "field_of_study"],
                "optional_fields": ["gpa", "honors", "transcript_hash"],
                "issuer_requirements": ["government", "admin"]
            },
            cls.LICENSE: {
                "required_fields": ["license_type", "license_number", "issue_date", "expiry_date"],
                "optional_fields": ["restrictions", "endorsements"],
                "issuer_requirements": ["government", "admin"]
            },
            cls.VACCINATION: {
                "required_fields": ["vaccine_type", "vaccination_date", "batch_number", "provider"],
                "optional_fields": ["next_dose_date", "side_effects"],
                "issuer_requirements": ["government", "admin"]
            }
        }
        
        return schemas.get(credential_type, {
            "required_fields": ["data"],
            "optional_fields": [],
            "issuer_requirements": ["government", "admin"]
        })


class CredentialError(Exception):
    """Custom exception for credential operations."""
    
    def __init__(self, message: str, code: str = "CREDENTIAL_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}


class CredentialService:
    """
    Service for managing verifiable credentials in the digital identity platform.
    
    This service handles the complete lifecycle of verifiable credentials:
    - Issuance by authorized entities
    - Storage on blockchain and MongoDB
    - Verification of authenticity
    - Revocation when necessary
    - Integration with DID documents
    """
    
    def __init__(self):
        """Initialize credential service."""
        self.collection_name = 'credentials'
        self.user_service = UserService()
    
    def issue_credential(self, issuer_id: str, user_id: str, credential_type: str, 
                        credential_data: Dict[str, Any], expires_in_days: int = 365) -> Dict[str, Any]:
        """
        Issue a new verifiable credential to a user.
        
        Args:
            issuer_id: ID of the entity issuing the credential
            user_id: ID of the user receiving the credential
            credential_type: Type of credential being issued
            credential_data: The credential data/claims
            expires_in_days: Number of days until credential expires
            
        Returns:
            Dict containing the issued credential information
            
        Raises:
            CredentialError: If issuance fails
        """
        try:
            # Validate inputs
            if not all([issuer_id, user_id, credential_type, credential_data]):
                raise CredentialError("Missing required parameters for credential issuance", "MISSING_PARAMS")
            
            # Validate credential type
            if credential_type not in CredentialType.get_all_types():
                raise CredentialError(f"Invalid credential type: {credential_type}", "INVALID_TYPE")
            
            # Verify issuer exists and has proper role
            issuer = self.user_service.get_user_by_id(issuer_id)
            if not issuer:
                raise CredentialError("Issuer not found", "ISSUER_NOT_FOUND")
            
            schema = CredentialType.get_credential_schema(credential_type)
            issuer_role = issuer.get('role', 'citizen')
            if issuer_role not in schema.get('issuer_requirements', ['government']):
                raise CredentialError(
                    f"Issuer role '{issuer_role}' not authorized to issue {credential_type} credentials",
                    "UNAUTHORIZED_ISSUER"
                )
            
            # Verify recipient exists
            recipient = self.user_service.get_user_by_id(user_id)
            if not recipient:
                raise CredentialError("Credential recipient not found", "RECIPIENT_NOT_FOUND")
            
            # Validate credential data against schema
            self._validate_credential_data(credential_type, credential_data)
            
            # Generate credential ID and create credential record
            credential_id = f"CRED-{uuid.uuid4().hex[:16].upper()}"
            expires_at = datetime.utcnow() + timedelta(days=expires_in_days) if expires_in_days > 0 else None
            
            # Get recipient's DID
            recipient_did = recipient.get('did_id')
            if not recipient_did:
                # Create DID if user doesn't have one
                from app.blockchain.did_service import create_did_for_user
                did_info = create_did_for_user(user_id, {'credential_issuance': True})
                recipient_did = did_info.get('did')
                
                # Update user record with DID
                self.user_service.update_user_did(user_id, recipient_did)
            
            # Get issuer's DID (for issuer field)
            issuer_did = issuer.get('did_id', f"did:system:issuer:{issuer_id}")
            
            # Create credential record for blockchain
            credential_record = CredentialRecord(
                credential_id=credential_id,
                issuer_did=issuer_did,
                subject_did=recipient_did,
                schema_id=f"schema:v1:{credential_type}",
                claims=credential_data,
                created_at=datetime.utcnow(),
                expires_at=expires_at
            )
            
            # Store credential on blockchain
            blockchain_service = get_blockchain_service()
            blockchain_result = blockchain_service.issue_credential(
                issuer_id=issuer_id,
                subject_id=user_id,
                credential_data=credential_record.to_dict()
            )
            
            # Update credential with blockchain transaction ID
            credential_record.blockchain_tx_id = blockchain_result.get('transaction_id')
            
            # Store credential in MongoDB for fast access
            mongo_credential = {
                'user_id': user_id,
                'credential_id': credential_id,
                'type': credential_type,
                'issuer_id': issuer_id,
                'issuer_did': issuer_did,
                'subject_did': recipient_did,
                'data': credential_data,
                'issued_at': datetime.utcnow(),
                'expires_at': expires_at,
                'revoked': False,
                'revoked_at': None,
                'revocation_reason': None,
                'blockchain_tx_id': credential_record.blockchain_tx_id,
                'schema_version': "1.0",
                'status': 'active'
            }
            
            result = mongo.db[self.collection_name].insert_one(mongo_credential)
            mongo_credential['_id'] = str(result.inserted_id)
            
            logger.info(f"Issued credential {credential_id} of type {credential_type} to user {user_id}")
            
            # Return credential information (without sensitive blockchain details)
            return {
                'credential_id': credential_id,
                'type': credential_type,
                'user_id': user_id,
                'issuer_id': issuer_id,
                'subject_did': recipient_did,
                'issued_at': mongo_credential['issued_at'],
                'expires_at': mongo_credential['expires_at'],
                'status': 'active',
                'blockchain_anchored': bool(credential_record.blockchain_tx_id),
                'data': credential_data
            }
            
        except CredentialError:
            raise
        except BlockchainError as e:
            logger.error(f"Blockchain error during credential issuance: {str(e)}")
            raise CredentialError(f"Failed to anchor credential on blockchain: {str(e)}", "BLOCKCHAIN_ERROR")
        except Exception as e:
            logger.error(f"Unexpected error during credential issuance: {str(e)}")
            raise CredentialError(f"Credential issuance failed: {str(e)}", "ISSUANCE_FAILED")
    
    def verify_credential(self, credential_id: str, include_blockchain_verification: bool = True) -> Dict[str, Any]:
        """
        Verify the authenticity and validity of a credential.
        
        Args:
            credential_id: ID of the credential to verify
            include_blockchain_verification: Whether to verify against blockchain
            
        Returns:
            Dict containing verification results
            
        Raises:
            CredentialError: If verification fails
        """
        try:
            # Get credential from MongoDB
            credential = mongo.db[self.collection_name].find_one({'credential_id': credential_id})
            
            if not credential:
                return {
                    'valid': False,
                    'credential_id': credential_id,
                    'error': 'Credential not found',
                    'error_code': 'NOT_FOUND'
                }
            
            verification_result = {
                'valid': True,
                'credential_id': credential_id,
                'type': credential.get('type'),
                'user_id': credential.get('user_id'),
                'issuer_id': credential.get('issuer_id'),
                'issued_at': credential.get('issued_at'),
                'expires_at': credential.get('expires_at'),
                'status': credential.get('status', 'unknown'),
                'checks': {}
            }
            
            # Check if credential is revoked
            if credential.get('revoked', False):
                verification_result['valid'] = False
                verification_result['error'] = 'Credential has been revoked'
                verification_result['error_code'] = 'REVOKED'
                verification_result['revoked_at'] = credential.get('revoked_at')
                verification_result['revocation_reason'] = credential.get('revocation_reason')
                return verification_result
            
            verification_result['checks']['revocation_status'] = 'not_revoked'
            
            # Check expiration
            expires_at = credential.get('expires_at')
            if expires_at and datetime.utcnow() > expires_at:
                verification_result['valid'] = False
                verification_result['error'] = 'Credential has expired'
                verification_result['error_code'] = 'EXPIRED'
                return verification_result
            
            verification_result['checks']['expiration'] = 'valid' if expires_at else 'no_expiration'
            
            # Check issuer validity
            issuer = self.user_service.get_user_by_id(credential.get('issuer_id'))
            if not issuer:
                verification_result['valid'] = False
                verification_result['error'] = 'Issuer not found'
                verification_result['error_code'] = 'ISSUER_NOT_FOUND'
                return verification_result
            
            verification_result['checks']['issuer'] = 'valid'
            verification_result['issuer_name'] = issuer.get('profile', {}).get('first_name', 'Unknown')
            verification_result['issuer_role'] = issuer.get('role', 'unknown')
            
            # Check subject validity
            subject = self.user_service.get_user_by_id(credential.get('user_id'))
            if not subject:
                verification_result['valid'] = False
                verification_result['error'] = 'Credential subject not found'
                verification_result['error_code'] = 'SUBJECT_NOT_FOUND'
                return verification_result
            
            verification_result['checks']['subject'] = 'valid'
            
            # Blockchain verification (if requested and available)
            if include_blockchain_verification and credential.get('blockchain_tx_id'):
                try:
                    blockchain_service = get_blockchain_service()
                    blockchain_credential = blockchain_service.get_credential(credential_id)
                    
                    if blockchain_credential:
                        verification_result['checks']['blockchain'] = 'verified'
                        verification_result['blockchain_anchored'] = True
                    else:
                        verification_result['checks']['blockchain'] = 'not_found_on_blockchain'
                        verification_result['blockchain_anchored'] = False
                        
                except Exception as e:
                    logger.warning(f"Blockchain verification failed for credential {credential_id}: {str(e)}")
                    verification_result['checks']['blockchain'] = 'verification_failed'
                    verification_result['blockchain_anchored'] = False
            else:
                verification_result['checks']['blockchain'] = 'not_requested'
                verification_result['blockchain_anchored'] = bool(credential.get('blockchain_tx_id'))
            
            # Data integrity check (basic)
            credential_data = credential.get('data', {})
            schema = CredentialType.get_credential_schema(credential.get('type', ''))
            required_fields = schema.get('required_fields', [])
            
            missing_fields = [field for field in required_fields if field not in credential_data]
            if missing_fields:
                verification_result['warnings'] = [f"Missing required fields: {missing_fields}"]
            
            verification_result['checks']['data_integrity'] = 'valid' if not missing_fields else 'warnings'
            
            logger.info(f"Verified credential {credential_id}: valid={verification_result['valid']}")
            
            return verification_result
            
        except Exception as e:
            logger.error(f"Error verifying credential {credential_id}: {str(e)}")
            return {
                'valid': False,
                'credential_id': credential_id,
                'error': f"Verification failed: {str(e)}",
                'error_code': 'VERIFICATION_ERROR'
            }
    
    def revoke_credential(self, credential_id: str, revoked_by: str, reason: str = "Revoked by issuer") -> Dict[str, Any]:
        """
        Revoke a credential, making it invalid.
        
        Args:
            credential_id: ID of the credential to revoke
            revoked_by: ID of the user revoking the credential
            reason: Reason for revocation
            
        Returns:
            Dict containing revocation result
            
        Raises:
            CredentialError: If revocation fails
        """
        try:
            # Get credential
            credential = mongo.db[self.collection_name].find_one({'credential_id': credential_id})
            
            if not credential:
                raise CredentialError("Credential not found", "NOT_FOUND")
            
            if credential.get('revoked', False):
                raise CredentialError("Credential is already revoked", "ALREADY_REVOKED")
            
            # Verify revocation authority
            revoker = self.user_service.get_user_by_id(revoked_by)
            if not revoker:
                raise CredentialError("Revoker not found", "REVOKER_NOT_FOUND")
            
            # Check if user has authority to revoke (issuer or admin)
            revoker_role = revoker.get('role', 'citizen')
            credential_issuer = credential.get('issuer_id')
            
            if revoker_role not in ['admin'] and revoked_by != credential_issuer:
                raise CredentialError("Insufficient authority to revoke credential", "UNAUTHORIZED_REVOCATION")
            
            # Update credential in MongoDB
            revocation_time = datetime.utcnow()
            update_result = mongo.db[self.collection_name].update_one(
                {'credential_id': credential_id},
                {
                    '$set': {
                        'revoked': True,
                        'revoked_at': revocation_time,
                        'revocation_reason': reason,
                        'revoked_by': revoked_by,
                        'status': 'revoked'
                    }
                }
            )
            
            if update_result.modified_count == 0:
                raise CredentialError("Failed to update credential revocation status", "UPDATE_FAILED")
            
            # Revoke on blockchain
            try:
                blockchain_service = get_blockchain_service()
                blockchain_result = blockchain_service.revoke_credential(credential_id, reason)
                logger.info(f"Credential {credential_id} revoked on blockchain: {blockchain_result}")
            except Exception as e:
                logger.warning(f"Failed to revoke credential {credential_id} on blockchain: {str(e)}")
                # Continue - MongoDB revocation is sufficient for basic functionality
            
            logger.info(f"Revoked credential {credential_id} by {revoked_by}: {reason}")
            
            return {
                'credential_id': credential_id,
                'revoked': True,
                'revoked_at': revocation_time,
                'revoked_by': revoked_by,
                'reason': reason,
                'status': 'revoked'
            }
            
        except CredentialError:
            raise
        except Exception as e:
            logger.error(f"Error revoking credential {credential_id}: {str(e)}")
            raise CredentialError(f"Credential revocation failed: {str(e)}", "REVOCATION_FAILED")
    
    def get_user_credentials(self, user_id: str, include_revoked: bool = False) -> List[Dict[str, Any]]:
        """
        Get all credentials for a user.
        
        Args:
            user_id: ID of the user
            include_revoked: Whether to include revoked credentials
            
        Returns:
            List of credential dictionaries
        """
        try:
            query = {'user_id': user_id}
            if not include_revoked:
                query['revoked'] = False
            
            credentials = list(mongo.db[self.collection_name].find(query))
            
            # Convert ObjectId to string and clean up data
            for credential in credentials:
                credential['_id'] = str(credential['_id'])
                # Remove sensitive blockchain details from list view
                credential.pop('blockchain_tx_id', None)
            
            return credentials
            
        except Exception as e:
            logger.error(f"Error getting credentials for user {user_id}: {str(e)}")
            return []
    
    def get_credential_statistics(self) -> Dict[str, Any]:
        """Get credential statistics for administrative purposes."""
        try:
            total_credentials = mongo.db[self.collection_name].count_documents({})
            active_credentials = mongo.db[self.collection_name].count_documents({'revoked': False})
            revoked_credentials = mongo.db[self.collection_name].count_documents({'revoked': True})
            
            # Get credentials by type
            pipeline = [
                {'$group': {'_id': '$type', 'count': {'$sum': 1}}},
                {'$sort': {'count': -1}}
            ]
            
            types_stats = list(mongo.db[self.collection_name].aggregate(pipeline))
            
            return {
                'total_credentials': total_credentials,
                'active_credentials': active_credentials,
                'revoked_credentials': revoked_credentials,
                'by_type': {stat['_id']: stat['count'] for stat in types_stats}
            }
            
        except Exception as e:
            logger.error(f"Error getting credential statistics: {str(e)}")
            return {'error': str(e)}
    
    def _validate_credential_data(self, credential_type: str, credential_data: Dict[str, Any]):
        """
        Validate credential data against schema.
        
        Args:
            credential_type: Type of credential
            credential_data: The credential data to validate
            
        Raises:
            CredentialError: If validation fails
        """
        schema = CredentialType.get_credential_schema(credential_type)
        required_fields = schema.get('required_fields', [])
        
        # Check required fields
        missing_fields = [field for field in required_fields if field not in credential_data]
        if missing_fields:
            raise CredentialError(
                f"Missing required fields for {credential_type}: {missing_fields}",
                "MISSING_REQUIRED_FIELDS",
                {'missing_fields': missing_fields, 'required_fields': required_fields}
            )
        
        # Basic data type validation
        for field, value in credential_data.items():
            if value is None or (isinstance(value, str) and not value.strip()):
                raise CredentialError(f"Field '{field}' cannot be empty", "EMPTY_FIELD")


# Convenience functions for easy access
def issue_credential(issuer_id: str, user_id: str, credential_type: str, 
                    credential_data: Dict[str, Any], expires_in_days: int = 365) -> Dict[str, Any]:
    """Issue a credential using the credential service."""
    service = CredentialService()
    return service.issue_credential(issuer_id, user_id, credential_type, credential_data, expires_in_days)


def verify_credential(credential_id: str, include_blockchain_verification: bool = True) -> Dict[str, Any]:
    """Verify a credential using the credential service."""
    service = CredentialService()
    return service.verify_credential(credential_id, include_blockchain_verification)


def revoke_credential(credential_id: str, revoked_by: str, reason: str = "Revoked by issuer") -> Dict[str, Any]:
    """Revoke a credential using the credential service."""
    service = CredentialService()
    return service.revoke_credential(credential_id, revoked_by, reason) 
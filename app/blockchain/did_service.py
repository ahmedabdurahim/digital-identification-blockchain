"""
DID Service: High-level DID operations using blockchain providers.

This service provides user-friendly methods for DID creation, management,
and operations, abstracting away the underlying blockchain complexity.
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from flask import current_app

from app.extensions import mongo
from app.blockchain.models import DIDRecord
from app.services.blockchain_service import get_blockchain_service, BlockchainError

logger = logging.getLogger(__name__)


class DIDService:
    """
    High-level service for DID operations.
    
    This service coordinates between the blockchain providers and local storage,
    providing caching, validation, and user-friendly APIs for DID operations.
    """
    
    def __init__(self):
        """Initialize DID service."""
        self.collection_name = 'dids'
    
    def create_user_did(self, user_id: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create a new DID for a user.
        
        This method:
        1. Creates a DID using the blockchain provider
        2. Stores it in MongoDB for fast access
        3. Returns the DID information
        
        Args:
            user_id: Internal user ID (MongoDB ObjectId as string)
            metadata: Optional metadata (email, name, etc.)
            
        Returns:
            Dict containing DID information
            
        Raises:
            BlockchainError: If DID creation fails
            ValueError: If user already has a DID
        """
        try:
            # Check if user already has a DID by searching for existing DIDs
            existing_did = self.get_user_did(user_id)
            if existing_did:
                raise ValueError(f"User {user_id} already has a DID: {existing_did['did']}")
            
            # Prepare metadata
            did_metadata = metadata or {}
            did_metadata.update({
                'user_id': user_id,
                'created_by': 'did_service',
                'created_at': datetime.utcnow().isoformat()
            })
            
            # Create DID using blockchain service
            blockchain_service = get_blockchain_service(current_app)
            did = blockchain_service.create_did(user_id, did_metadata)
            
            # Create DID record for local storage
            did_record = DIDRecord(
                did=did,
                owner_id=user_id,
                metadata=did_metadata,
                created_at=datetime.utcnow(),
                is_anchored=False  # Initially not anchored
            )
            
            # Store in MongoDB
            mongo.db[self.collection_name].insert_one(did_record.to_dict())
            
            logger.info(f"Created DID {did} for user {user_id}")
            
            return {
                'did': did,
                'user_id': user_id,
                'metadata': did_metadata,
                'is_anchored': False,
                'created_at': did_record.created_at.isoformat()
            }
            
        except BlockchainError:
            raise
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"Failed to create DID for user {user_id}: {str(e)}")
            raise BlockchainError(f"DID creation failed: {str(e)}")
    
    def get_user_did(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the DID for a user from local storage.
        
        Args:
            user_id: Internal user ID
            
        Returns:
            Dict containing DID information or None if not found
        """
        try:
            did_doc = mongo.db[self.collection_name].find_one({'owner_id': user_id})
            if did_doc:
                # Remove MongoDB's _id field
                did_doc.pop('_id', None)
                return did_doc
            return None
            
        except Exception as e:
            logger.error(f"Failed to retrieve DID for user {user_id}: {str(e)}")
            return None
    
    def get_did_info(self, did: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed DID information from both local storage and blockchain.
        
        Args:
            did: The DID to look up
            
        Returns:
            Dict containing detailed DID information
        """
        try:
            # First check local storage
            local_record = mongo.db[self.collection_name].find_one({'did': did})
            
            # Then get from blockchain for most current info
            blockchain_service = get_blockchain_service(current_app)
            blockchain_info = blockchain_service.get_did(did)
            
            # Combine information
            result = {
                'did': did,
                'local_record': local_record,
                'blockchain_info': blockchain_info,
                'last_updated': datetime.utcnow().isoformat()
            }
            
            if local_record:
                result['owner_id'] = local_record.get('owner_id')
                result['is_anchored'] = local_record.get('is_anchored', False)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to get DID info for {did}: {str(e)}")
            return None
    
    def anchor_user_did(self, user_id: str, additional_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Anchor a user's DID to the blockchain.
        
        This makes the DID publicly resolvable and immutable.
        
        Args:
            user_id: Internal user ID
            additional_metadata: Optional additional metadata for anchoring
            
        Returns:
            Dict containing anchoring results
            
        Raises:
            BlockchainError: If anchoring fails
            ValueError: If user doesn't have a DID
        """
        try:
            # Get user's DID
            user_did_info = self.get_user_did(user_id)
            if not user_did_info:
                raise ValueError(f"User {user_id} doesn't have a DID")
            
            did = user_did_info['did']
            
            # Check if already anchored
            if user_did_info.get('is_anchored', False):
                return {
                    'did': did,
                    'already_anchored': True,
                    'message': 'DID was already anchored'
                }
            
            # Prepare anchoring metadata
            anchor_metadata = user_did_info.get('metadata', {}).copy()
            if additional_metadata:
                anchor_metadata.update(additional_metadata)
            
            # Anchor using blockchain service
            blockchain_service = get_blockchain_service(current_app)
            anchor_result = blockchain_service.anchor_did(did, anchor_metadata)
            
            # Update local record
            mongo.db[self.collection_name].update_one(
                {'did': did},
                {
                    '$set': {
                        'is_anchored': True,
                        'anchored_at': datetime.utcnow(),
                        'blockchain_tx_id': anchor_result.get('transaction_id'),
                        'updated_at': datetime.utcnow()
                    }
                }
            )
            
            logger.info(f"Anchored DID {did} for user {user_id}")
            
            return {
                'did': did,
                'anchored': True,
                'transaction_id': anchor_result.get('transaction_id'),
                'anchored_at': datetime.utcnow().isoformat(),
                'blockchain_response': anchor_result
            }
            
        except BlockchainError:
            raise
        except Exception as e:
            logger.error(f"Failed to anchor DID for user {user_id}: {str(e)}")
            raise BlockchainError(f"DID anchoring failed: {str(e)}")
    
    def list_user_dids(self, user_id: str) -> List[Dict[str, Any]]:
        """
        List all DIDs owned by a user.
        
        Args:
            user_id: Internal user ID
            
        Returns:
            List of DID records
        """
        try:
            dids = list(mongo.db[self.collection_name].find({'owner_id': user_id}))
            # Remove MongoDB _id fields
            for did_record in dids:
                did_record.pop('_id', None)
            return dids
            
        except Exception as e:
            logger.error(f"Failed to list DIDs for user {user_id}: {str(e)}")
            return []
    
    def validate_did_format(self, did: str) -> bool:
        """
        Validate DID format according to W3C DID specification.
        
        Args:
            did: The DID string to validate
            
        Returns:
            bool: True if valid format
        """
        try:
            # Basic DID format validation: did:method:identifier
            parts = did.split(':')
            return (
                len(parts) >= 3 and
                parts[0] == 'did' and
                len(parts[1]) > 0 and  # method name
                len(parts[2]) > 0      # identifier
            )
        except Exception:
            return False
    
    def search_dids(self, query: Dict[str, Any], limit: int = 100) -> List[Dict[str, Any]]:
        """
        Search DIDs by metadata or other criteria.
        
        Args:
            query: MongoDB query dictionary
            limit: Maximum number of results
            
        Returns:
            List of matching DID records
        """
        try:
            results = list(mongo.db[self.collection_name].find(query).limit(limit))
            # Remove MongoDB _id fields
            for record in results:
                record.pop('_id', None)
            return results
            
        except Exception as e:
            logger.error(f"Failed to search DIDs: {str(e)}")
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about DIDs in the system.
        
        Returns:
            Dict containing DID statistics
        """
        try:
            total_dids = mongo.db[self.collection_name].count_documents({})
            anchored_dids = mongo.db[self.collection_name].count_documents({'is_anchored': True})
            
            # Get blockchain provider stats if available
            blockchain_stats = {}
            try:
                blockchain_service = get_blockchain_service(current_app)
                if hasattr(blockchain_service.provider, 'get_stats'):
                    blockchain_stats = blockchain_service.provider.get_stats()
            except Exception:
                pass
            
            return {
                'total_dids': total_dids,
                'anchored_dids': anchored_dids,
                'unanchored_dids': total_dids - anchored_dids,
                'blockchain_provider': current_app.config.get('BLOCKCHAIN_PROVIDER', 'unknown'),
                'blockchain_stats': blockchain_stats
            }
            
        except Exception as e:
            logger.error(f"Failed to get DID statistics: {str(e)}")
            return {'error': str(e)}


# Convenience functions for use in routes
def create_did_for_user(user_id: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Convenience function to create a DID for a user.
    
    Args:
        user_id: Internal user ID
        metadata: Optional metadata
        
    Returns:
        Dict containing DID information
    """
    service = DIDService()
    return service.create_user_did(user_id, metadata)


def get_user_main_did(user_id: str) -> Optional[str]:
    """
    Get the main DID for a user (convenience function).
    
    Args:
        user_id: Internal user ID
        
    Returns:
        DID string or None if not found
    """
    service = DIDService()
    did_info = service.get_user_did(user_id)
    return did_info['did'] if did_info else None

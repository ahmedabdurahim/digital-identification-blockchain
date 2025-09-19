"""
Service package init. Exports blockchain service factory and reference.
"""
from app.services.blockchain_service import get_blockchain_service, BlockchainService

blockchain_service = None  # Will be set by get_blockchain_service(app)

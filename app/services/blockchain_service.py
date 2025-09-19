"""
Blockchain service layer for DID and credential operations.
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
from app.blockchain.providers.base import BlockchainProvider, BlockchainError
from app.blockchain.providers.mock_provider import MockProvider
from app.blockchain.providers.indy_provider import IndyProvider

logger = logging.getLogger("app.blockchain")


class BlockchainService:
    """
    Wrapper for blockchain provider. Instantiates provider based on app config.
    """
    def __init__(self, app: Flask):
        self.app = app
        provider_name = app.config.get('BLOCKCHAIN_PROVIDER', 'mock')
        if provider_name == 'mock':
            self.provider = MockProvider(app)
        elif provider_name == 'indy':
            self.provider = IndyProvider(app)
        else:
            raise BlockchainError(f"Unknown provider: {provider_name}")

    def create_did(self, owner_id: str, metadata: dict) -> str:
        try:
            return self.provider.create_did(owner_id, metadata)
        except Exception as e:
            logger.error(f"create_did error: {e}")
            raise BlockchainError(str(e))

    def anchor_did(self, did: str, metadata: dict) -> dict:
        try:
            return self.provider.anchor_did(did, metadata)
        except Exception as e:
            logger.error(f"anchor_did error: {e}")
            raise BlockchainError(str(e))

    def get_did(self, did: str) -> dict:
        try:
            return self.provider.get_did(did)
        except Exception as e:
            logger.error(f"get_did error: {e}")
            raise BlockchainError(str(e))

    def issue_credential(self, issuer_id: str, subject_id: str, credential_data: dict) -> dict:
        try:
            # Extract DIDs from credential data or use defaults
            issuer_did = credential_data.get('issuer_did', f"did:mock:{issuer_id}")
            subject_did = credential_data.get('subject_did', f"did:mock:{subject_id}")
            claims = credential_data.get('claims', credential_data)
            
            result = self.provider.issue_credential(issuer_did, subject_did, claims)
            
            # Return transaction ID for credential service
            return {
                'transaction_id': result.get('blockchain_tx_id'),
                'credential_id': result.get('credential_id'),
                'status': 'success'
            }
        except Exception as e:
            logger.error(f"issue_credential error: {e}")
            raise BlockchainError(str(e))

    def get_credential(self, credential_id: str) -> Optional[dict]:
        try:
            # Check if credential exists in provider storage
            if hasattr(self.provider, '_credentials') and credential_id in self.provider._credentials:
                return self.provider._credentials[credential_id]
            return None
        except Exception as e:
            logger.error(f"get_credential error: {e}")
            return None

    def revoke_credential(self, credential_id: str, reason: Optional[str] = None) -> bool:
        try:
            return self.provider.revoke_credential(credential_id, reason)
        except Exception as e:
            logger.error(f"revoke_credential error: {e}")
            raise BlockchainError(str(e))

    def verify_credential(self, presentation: dict) -> dict:
        try:
            return self.provider.verify_credential(presentation)
        except Exception as e:
            logger.error(f"verify_credential error: {e}")
            raise BlockchainError(str(e))

    def check_revocation_status(self, credential_id: str) -> bool:
        try:
            return self.provider.check_revocation_status(credential_id)
        except Exception as e:
            logger.error(f"check_revocation_status error: {e}")
            raise BlockchainError(str(e))


def get_blockchain_service(app: Flask) -> BlockchainService:
    """
    Factory to get or create BlockchainService attached to Flask app.
    """
    if 'blockchain' not in app.extensions:
        app.extensions['blockchain'] = BlockchainService(app)
    return app.extensions['blockchain']

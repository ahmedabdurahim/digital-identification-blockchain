"""
ACA-Py Service - HTTP API Interface
===================================

This service provides a clean interface to the Aries Cloud Agent Python (ACA-Py)
Admin API via HTTP requests. This approach decouples the Flask application from
ACA-Py internals and allows for better service isolation.

Features:
- DID creation and management
- Credential issuance and revocation
- Proof verification and validation
- Connection management
- Error handling and logging

Environment Variables:
- ACA_PY_ADMIN_URL: URL to ACA-Py admin API (default: http://localhost:8030)
- ACA_PY_ADMIN_API_KEY: Optional API key for ACA-Py admin endpoints
"""

import json
import logging
import os
import requests
from datetime import datetime
from typing import Dict, Any, Optional, List
from flask import current_app

# Configure logging
logger = logging.getLogger(__name__)

# Configuration
DEFAULT_ACA_PY_URL = "http://localhost:8030"
ACA_PY_ADMIN_URL = os.getenv("ACA_PY_ADMIN_URL", DEFAULT_ACA_PY_URL)
ACA_PY_ADMIN_API_KEY = os.getenv("ACA_PY_ADMIN_API_KEY")

# Request timeout configuration
REQUEST_TIMEOUT = 30
RETRY_COUNT = 3


class ACAConnectionError(Exception):
    """Raised when ACA-Py service is not accessible."""
    pass


class ACAValidationError(Exception):
    """Raised when request validation fails."""
    pass


class ACAOperationError(Exception):
    """Raised when ACA-Py operation fails."""
    pass


class ACAService:
    """
    Service class for interacting with ACA-Py Admin API.
    
    This class provides a clean interface to ACA-Py functionality via HTTP calls,
    eliminating the need for direct Python module imports from aries-cloudagent.
    """
    
    def __init__(self, admin_url: str = None, api_key: str = None):
        """
        Initialize ACA-Py service.
        
        Args:
            admin_url: ACA-Py admin API URL
            api_key: Optional API key for authentication
        """
        self.admin_url = admin_url or ACA_PY_ADMIN_URL
        self.api_key = api_key or ACA_PY_ADMIN_API_KEY
        self.session = requests.Session()
        
        # Set up authentication headers
        if self.api_key:
            self.session.headers.update({
                'X-API-Key': self.api_key
            })
        
        # Set default headers
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
    
    def _make_request(self, method: str, endpoint: str, data: Dict = None, 
                     params: Dict = None) -> Dict[str, Any]:
        """
        Make HTTP request to ACA-Py Admin API with error handling.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path
            data: Request body data
            params: Query parameters
            
        Returns:
            Response data as dictionary
            
        Raises:
            ACAConnectionError: When ACA-Py is not accessible
            ACAOperationError: When operation fails
        """
        url = f"{self.admin_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        try:
            logger.debug(f"ACA-Py API call: {method} {url}")
            
            response = self.session.request(
                method=method,
                url=url,
                json=data,
                params=params,
                timeout=REQUEST_TIMEOUT
            )
            
            # Log response for debugging
            logger.debug(f"ACA-Py response: {response.status_code} - {response.text[:200]}")
            
            # Handle successful responses
            if response.status_code in [200, 201, 202]:
                try:
                    return response.json() if response.text else {}
                except json.JSONDecodeError:
                    return {"message": "Success", "status_code": response.status_code}
            
            # Handle error responses
            try:
                error_data = response.json()
                error_message = error_data.get('detail', error_data.get('message', 'Unknown error'))
            except json.JSONDecodeError:
                error_message = response.text or f"HTTP {response.status_code} error"
            
            logger.error(f"ACA-Py API error: {response.status_code} - {error_message}")
            raise ACAOperationError(f"ACA-Py operation failed: {error_message}")
            
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Cannot connect to ACA-Py at {url}: {e}")
            raise ACAConnectionError(f"ACA-Py service not accessible at {self.admin_url}")
            
        except requests.exceptions.Timeout as e:
            logger.error(f"ACA-Py request timeout: {e}")
            raise ACAConnectionError("ACA-Py request timed out")
            
        except requests.exceptions.RequestException as e:
            logger.error(f"ACA-Py request error: {e}")
            raise ACAOperationError(f"Request failed: {str(e)}")
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check if ACA-Py service is healthy and responsive.
        
        Returns:
            Health status information
        """
        try:
            response = self._make_request('GET', '/status')
            return {
                'healthy': True,
                'status': response,
                'admin_url': self.admin_url
            }
        except Exception as e:
            return {
                'healthy': False,
                'error': str(e),
                'admin_url': self.admin_url
            }
    
    def create_did(self, method: str = "sov", seed: str = None) -> Dict[str, Any]:
        """
        Create a new DID.
        
        Args:
            method: DID method (sov, key, web)
            seed: Optional seed for deterministic DID generation
            
        Returns:
            DID creation result with DID and verkey
        """
        try:
            data = {"method": method}
            if seed:
                data["options"] = {"seed": seed}
            
            result = self._make_request('POST', '/wallet/did/create', data=data)
            
            logger.info(f"Created DID: {result.get('result', {}).get('did')}")
            return {
                'success': True,
                'did': result.get('result', {}).get('did'),
                'verkey': result.get('result', {}).get('verkey'),
                'method': method,
                'created_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to create DID: {e}")
            return {
                'success': False,
                'error': str(e),
                'did': None,
                'verkey': None
            }
    
    def get_public_did(self) -> Dict[str, Any]:
        """
        Get the current public DID.
        
        Returns:
            Public DID information
        """
        try:
            result = self._make_request('GET', '/wallet/did/public')
            
            if result.get('result'):
                return {
                    'success': True,
                    'did': result['result'].get('did'),
                    'verkey': result['result'].get('verkey')
                }
            else:
                return {
                    'success': False,
                    'error': 'No public DID set',
                    'did': None,
                    'verkey': None
                }
                
        except Exception as e:
            logger.error(f"Failed to get public DID: {e}")
            return {
                'success': False,
                'error': str(e),
                'did': None,
                'verkey': None
            }
    
    def set_public_did(self, did: str) -> Dict[str, Any]:
        """
        Set a DID as public.
        
        Args:
            did: The DID to set as public
            
        Returns:
            Operation result
        """
        try:
            result = self._make_request('POST', f'/wallet/did/public?did={did}')
            
            logger.info(f"Set public DID: {did}")
            return {
                'success': True,
                'did': result.get('result', {}).get('did'),
                'message': 'Public DID set successfully'
            }
            
        except Exception as e:
            logger.error(f"Failed to set public DID: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def create_schema(self, schema_name: str, schema_version: str, 
                     attributes: List[str]) -> Dict[str, Any]:
        """
        Create a credential schema.
        
        Args:
            schema_name: Name of the schema
            schema_version: Schema version
            attributes: List of attribute names
            
        Returns:
            Schema creation result
        """
        try:
            data = {
                "schema_name": schema_name,
                "schema_version": schema_version,
                "attributes": attributes
            }
            
            result = self._make_request('POST', '/schemas', data=data)
            
            schema_id = result.get('schema_id')
            logger.info(f"Created schema: {schema_id}")
            
            return {
                'success': True,
                'schema_id': schema_id,
                'schema_name': schema_name,
                'schema_version': schema_version,
                'attributes': attributes,
                'created_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to create schema: {e}")
            return {
                'success': False,
                'error': str(e),
                'schema_id': None
            }
    
    def create_credential_definition(self, schema_id: str, tag: str = None) -> Dict[str, Any]:
        """
        Create a credential definition.
        
        Args:
            schema_id: The schema ID to create credential definition for
            tag: Optional tag for the credential definition
            
        Returns:
            Credential definition creation result
        """
        try:
            data = {
                "schema_id": schema_id,
                "tag": tag or "default",
                "support_revocation": False
            }
            
            result = self._make_request('POST', '/credential-definitions', data=data)
            
            cred_def_id = result.get('credential_definition_id')
            logger.info(f"Created credential definition: {cred_def_id}")
            
            return {
                'success': True,
                'credential_definition_id': cred_def_id,
                'schema_id': schema_id,
                'tag': tag,
                'created_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to create credential definition: {e}")
            return {
                'success': False,
                'error': str(e),
                'credential_definition_id': None
            }
    
    def issue_credential(self, connection_id: str, credential_definition_id: str,
                        attributes: Dict[str, str], comment: str = None) -> Dict[str, Any]:
        """
        Issue a credential to a connection.
        
        Args:
            connection_id: Target connection ID
            credential_definition_id: Credential definition to use
            attributes: Credential attributes as key-value pairs
            comment: Optional comment for the credential
            
        Returns:
            Credential issuance result
        """
        try:
            # Convert attributes to ACA-Py format
            credential_preview = {
                "@type": "issue-credential/1.0/credential-preview",
                "attributes": [
                    {"name": name, "value": str(value)}
                    for name, value in attributes.items()
                ]
            }
            
            data = {
                "connection_id": connection_id,
                "credential_definition_id": credential_definition_id,
                "credential_preview": credential_preview,
                "auto_issue": True,
                "auto_remove": False
            }
            
            if comment:
                data["comment"] = comment
            
            result = self._make_request('POST', '/issue-credential/send', data=data)
            
            credential_exchange_id = result.get('credential_exchange_id')
            logger.info(f"Initiated credential issuance: {credential_exchange_id}")
            
            return {
                'success': True,
                'credential_exchange_id': credential_exchange_id,
                'connection_id': connection_id,
                'credential_definition_id': credential_definition_id,
                'attributes': attributes,
                'state': result.get('state'),
                'created_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to issue credential: {e}")
            return {
                'success': False,
                'error': str(e),
                'credential_exchange_id': None
            }
    
    def get_credential_records(self, connection_id: str = None, 
                              state: str = None) -> Dict[str, Any]:
        """
        Get credential exchange records.
        
        Args:
            connection_id: Filter by connection ID
            state: Filter by credential state
            
        Returns:
            List of credential records
        """
        try:
            params = {}
            if connection_id:
                params['connection_id'] = connection_id
            if state:
                params['state'] = state
            
            result = self._make_request('GET', '/issue-credential/records', params=params)
            
            records = result.get('results', [])
            logger.info(f"Retrieved {len(records)} credential records")
            
            return {
                'success': True,
                'records': records,
                'count': len(records)
            }
            
        except Exception as e:
            logger.error(f"Failed to get credential records: {e}")
            return {
                'success': False,
                'error': str(e),
                'records': [],
                'count': 0
            }
    
    def revoke_credential(self, credential_exchange_id: str, 
                         publish: bool = True) -> Dict[str, Any]:
        """
        Revoke a credential.
        
        Args:
            credential_exchange_id: The credential exchange ID to revoke
            publish: Whether to publish revocation to ledger
            
        Returns:
            Revocation result
        """
        try:
            data = {
                "publish": publish,
                "notify": True
            }
            
            result = self._make_request(
                'POST', 
                f'/issue-credential/records/{credential_exchange_id}/revoke',
                data=data
            )
            
            logger.info(f"Revoked credential: {credential_exchange_id}")
            
            return {
                'success': True,
                'credential_exchange_id': credential_exchange_id,
                'revoked_at': datetime.utcnow().isoformat(),
                'published': publish
            }
            
        except Exception as e:
            logger.error(f"Failed to revoke credential: {e}")
            return {
                'success': False,
                'error': str(e),
                'credential_exchange_id': credential_exchange_id
            }
    
    def create_proof_request(self, connection_id: str, proof_request: Dict[str, Any],
                           comment: str = None) -> Dict[str, Any]:
        """
        Send a proof request to a connection.
        
        Args:
            connection_id: Target connection ID
            proof_request: The proof request specification
            comment: Optional comment
            
        Returns:
            Proof request result
        """
        try:
            data = {
                "connection_id": connection_id,
                "proof_request": proof_request,
                "auto_verify": True
            }
            
            if comment:
                data["comment"] = comment
            
            result = self._make_request('POST', '/present-proof/send-request', data=data)
            
            presentation_exchange_id = result.get('presentation_exchange_id')
            logger.info(f"Sent proof request: {presentation_exchange_id}")
            
            return {
                'success': True,
                'presentation_exchange_id': presentation_exchange_id,
                'connection_id': connection_id,
                'state': result.get('state'),
                'created_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to send proof request: {e}")
            return {
                'success': False,
                'error': str(e),
                'presentation_exchange_id': None
            }
    
    def verify_presentation(self, presentation_exchange_id: str) -> Dict[str, Any]:
        """
        Verify a presentation.
        
        Args:
            presentation_exchange_id: The presentation exchange ID
            
        Returns:
            Verification result
        """
        try:
            result = self._make_request(
                'GET', 
                f'/present-proof/records/{presentation_exchange_id}'
            )
            
            verified = result.get('verified') == 'true'
            state = result.get('state')
            
            logger.info(f"Presentation verification: {presentation_exchange_id} - {verified}")
            
            return {
                'success': True,
                'presentation_exchange_id': presentation_exchange_id,
                'verified': verified,
                'state': state,
                'presentation': result.get('presentation'),
                'verified_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to verify presentation: {e}")
            return {
                'success': False,
                'error': str(e),
                'presentation_exchange_id': presentation_exchange_id,
                'verified': False
            }
    
    def create_invitation(self, alias: str = None, auto_accept: bool = True) -> Dict[str, Any]:
        """
        Create a connection invitation.
        
        Args:
            alias: Optional alias for the connection
            auto_accept: Whether to auto-accept the connection
            
        Returns:
            Invitation creation result
        """
        try:
            data = {
                "auto_accept": auto_accept,
                "public": False
            }
            
            if alias:
                data["alias"] = alias
            
            result = self._make_request('POST', '/connections/create-invitation', data=data)
            
            connection_id = result.get('connection_id')
            invitation = result.get('invitation')
            invitation_url = result.get('invitation_url')
            
            logger.info(f"Created invitation: {connection_id}")
            
            return {
                'success': True,
                'connection_id': connection_id,
                'invitation': invitation,
                'invitation_url': invitation_url,
                'created_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to create invitation: {e}")
            return {
                'success': False,
                'error': str(e),
                'connection_id': None,
                'invitation': None
            }
    
    def get_connections(self, state: str = None) -> Dict[str, Any]:
        """
        Get connection records.
        
        Args:
            state: Filter by connection state
            
        Returns:
            List of connections
        """
        try:
            params = {}
            if state:
                params['state'] = state
            
            result = self._make_request('GET', '/connections', params=params)
            
            connections = result.get('results', [])
            logger.info(f"Retrieved {len(connections)} connections")
            
            return {
                'success': True,
                'connections': connections,
                'count': len(connections)
            }
            
        except Exception as e:
            logger.error(f"Failed to get connections: {e}")
            return {
                'success': False,
                'error': str(e),
                'connections': [],
                'count': 0
            }


# Global service instance
aca_service = ACAService()


def get_aca_service() -> ACAService:
    """Get the global ACA-Py service instance."""
    return aca_service


# Convenience functions for backward compatibility
def create_did(method: str = "sov", seed: str = None) -> Dict[str, Any]:
    """Create a new DID via ACA-Py API."""
    return aca_service.create_did(method=method, seed=seed)


def issue_credential(connection_id: str, credential_definition_id: str,
                    attributes: Dict[str, str], comment: str = None) -> Dict[str, Any]:
    """Issue a credential via ACA-Py API."""
    return aca_service.issue_credential(
        connection_id=connection_id,
        credential_definition_id=credential_definition_id,
        attributes=attributes,
        comment=comment
    )


def revoke_credential(credential_exchange_id: str, publish: bool = True) -> Dict[str, Any]:
    """Revoke a credential via ACA-Py API."""
    return aca_service.revoke_credential(
        credential_exchange_id=credential_exchange_id,
        publish=publish
    )


def verify_credential(presentation_exchange_id: str) -> Dict[str, Any]:
    """Verify a credential presentation via ACA-Py API."""
    return aca_service.verify_presentation(presentation_exchange_id=presentation_exchange_id) 
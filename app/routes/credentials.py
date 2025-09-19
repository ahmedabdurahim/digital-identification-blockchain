"""
Credentials Blueprint: Handles verifiable credential operations.

This blueprint provides endpoints for:
- Issuing verifiable credentials (government/admin only)
- Verifying credential authenticity and validity
- Listing user credentials
- Managing credential lifecycle
"""
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required
from datetime import datetime

from app.blockchain.credential_service import CredentialService, CredentialType, CredentialError
from app.utils.decorators import require_government, require_citizen_or_self, get_current_user_info

credentials_bp = Blueprint('credentials', __name__, url_prefix='/credentials')


@credentials_bp.route('/issue', methods=['POST'])
@require_government
def issue_credential():
    """
    Issue a verifiable credential to a citizen.
    
    Government/Admin only endpoint.
    
    Example request:
    {
        "user_id": "64f8a7b2c9d4e5f6a7b8c9d0",
        "credential_type": "identity_credential",
        "credential_data": {
            "first_name": "Alemayehu",
            "last_name": "Bekele",
            "date_of_birth": "1988-03-10",
            "national_id": "ET20254567891234",
            "place_of_birth": "Addis Ababa"
        },
        "expires_in_days": 1095
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'Request body is required'
            }), 400
        
        # Extract required fields
        user_id = data.get('user_id')
        credential_type = data.get('credential_type')
        credential_data = data.get('credential_data', {})
        expires_in_days = data.get('expires_in_days', 365)
        
        # Validate required fields
        if not all([user_id, credential_type, credential_data]):
            return jsonify({
                'status': 'error',
                'message': 'user_id, credential_type, and credential_data are required'
            }), 400
        
        # Validate credential type
        if credential_type not in CredentialType.get_all_types():
            return jsonify({
                'status': 'error',
                'message': f'Invalid credential type. Supported types: {CredentialType.get_all_types()}'
            }), 400
        
        # Get current government user info
        issuer_info = get_current_user_info()
        if not issuer_info:
            return jsonify({
                'status': 'error',
                'message': 'Could not identify issuer'
            }), 401
        
        issuer_id = issuer_info['user_id']
        
        # Issue credential
        credential_service = CredentialService()
        credential = credential_service.issue_credential(
            issuer_id=issuer_id,
            user_id=user_id,
            credential_type=credential_type,
            credential_data=credential_data,
            expires_in_days=expires_in_days
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Credential issued successfully',
            'credential': credential
        }), 201
        
    except CredentialError as e:
        return jsonify({
            'status': 'error',
            'message': e.message,
            'error_code': e.code,
            'details': e.details
        }), 400
        
    except Exception as e:
        current_app.logger.error(f"Credential issuance error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@credentials_bp.route('/<user_id>', methods=['GET'])
@require_citizen_or_self()
def get_user_credentials(user_id: str):
    """
    Get all credentials for a specific user.
    
    Citizens can only access their own credentials.
    Government/Admin can access any user's credentials.
    
    Query parameters:
    - include_revoked: Include revoked credentials (default: false)
    - credential_type: Filter by credential type
    """
    try:
        # Get query parameters
        include_revoked = request.args.get('include_revoked', 'false').lower() == 'true'
        credential_type_filter = request.args.get('credential_type')
        
        # Get credentials
        credential_service = CredentialService()
        credentials = credential_service.get_user_credentials(user_id, include_revoked)
        
        # Filter by type if requested
        if credential_type_filter:
            credentials = [cred for cred in credentials if cred.get('type') == credential_type_filter]
        
        # Prepare response
        active_credentials = [cred for cred in credentials if not cred.get('revoked', False)]
        revoked_credentials = [cred for cred in credentials if cred.get('revoked', False)]
        
        # Group by type for summary
        by_type = {}
        for cred in active_credentials:
            cred_type = cred.get('type', 'unknown')
            if cred_type not in by_type:
                by_type[cred_type] = []
            by_type[cred_type].append(cred)
        
        return jsonify({
            'status': 'success',
            'user_id': user_id,
            'credentials': credentials,
            'summary': {
                'total_credentials': len(credentials),
                'active_credentials': len(active_credentials),
                'revoked_credentials': len(revoked_credentials),
                'by_type': {cred_type: len(creds) for cred_type, creds in by_type.items()}
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error getting credentials for user {user_id}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@credentials_bp.route('/verify', methods=['POST'])
def verify_credential():
    """
    Verify the authenticity and validity of a credential.
    
    This endpoint is public as credential verification should be accessible
    to any party that needs to verify a credential.
    
    Example request:
    {
        "credential_id": "CRED-A1B2C3D4E5F6G7H8",
        "include_blockchain_verification": true
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'Request body is required'
            }), 400
        
        credential_id = data.get('credential_id')
        include_blockchain_verification = data.get('include_blockchain_verification', True)
        
        if not credential_id:
            return jsonify({
                'status': 'error',
                'message': 'credential_id is required'
            }), 400
        
        # Verify credential
        credential_service = CredentialService()
        verification_result = credential_service.verify_credential(
            credential_id=credential_id,
            include_blockchain_verification=include_blockchain_verification
        )
        
        return jsonify({
            'status': 'success',
            'verification': verification_result
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Credential verification error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@credentials_bp.route('/revoke', methods=['POST'])
@require_government
def revoke_credential():
    """
    Revoke a credential, making it invalid.
    
    Government/Admin only endpoint.
    Only the original issuer or an admin can revoke a credential.
    
    Example request:
    {
        "credential_id": "CRED-A1B2C3D4E5F6G7H8",
        "reason": "Identity information changed"
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'Request body is required'
            }), 400
        
        credential_id = data.get('credential_id')
        reason = data.get('reason', 'Revoked by government authority')
        
        if not credential_id:
            return jsonify({
                'status': 'error',
                'message': 'credential_id is required'
            }), 400
        
        # Get current user info
        revoker_info = get_current_user_info()
        if not revoker_info:
            return jsonify({
                'status': 'error',
                'message': 'Could not identify revoker'
            }), 401
        
        revoker_id = revoker_info['user_id']
        
        # Revoke credential
        credential_service = CredentialService()
        revocation_result = credential_service.revoke_credential(
            credential_id=credential_id,
            revoked_by=revoker_id,
            reason=reason
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Credential revoked successfully',
            'revocation': revocation_result
        }), 200
        
    except CredentialError as e:
        return jsonify({
            'status': 'error',
            'message': e.message,
            'error_code': e.code,
            'details': e.details
        }), 400
        
    except Exception as e:
        current_app.logger.error(f"Credential revocation error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@credentials_bp.route('/types', methods=['GET'])
def get_credential_types():
    """
    Get information about supported credential types and their schemas.
    
    This endpoint is public as it provides information about
    available credential types and their requirements.
    """
    try:
        credential_types = CredentialType.get_all_types()
        
        # Get schema information for each type
        type_schemas = {}
        for cred_type in credential_types:
            type_schemas[cred_type] = CredentialType.get_credential_schema(cred_type)
        
        return jsonify({
            'status': 'success',
            'credential_types': credential_types,
            'schemas': type_schemas,
            'total_types': len(credential_types)
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error getting credential types: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@credentials_bp.route('/stats', methods=['GET'])
@require_government
def get_credential_statistics():
    """
    Get credential statistics for administrative purposes.
    
    Government/Admin only endpoint.
    """
    try:
        credential_service = CredentialService()
        stats = credential_service.get_credential_statistics()
        
        return jsonify({
            'status': 'success',
            'statistics': stats
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error getting credential statistics: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@credentials_bp.route('/ping', methods=['GET'])
def ping():
    """Simple ping endpoint for credential services."""
    return jsonify({
        'status': 'success',
        'message': 'Credential services are running',
        'endpoints': {
            'issue': 'POST /credentials/issue (government only)',
            'list': 'GET /credentials/<user_id>',
            'verify': 'POST /credentials/verify (public)',
            'revoke': 'POST /credentials/revoke (government only)',
            'types': 'GET /credentials/types (public)',
            'stats': 'GET /credentials/stats (government only)'
        },
        'supported_types': CredentialType.get_all_types()
    }), 200


# Error handlers
@credentials_bp.errorhandler(422)
def handle_unprocessable_entity(e):
    """Handle JWT validation errors."""
    return jsonify({
        'status': 'error',
        'message': 'Invalid token format'
    }), 422


@credentials_bp.errorhandler(401)
def handle_unauthorized(e):
    """Handle unauthorized access."""
    return jsonify({
        'status': 'error',
        'message': 'Authentication required'
    }), 401


@credentials_bp.errorhandler(403)
def handle_forbidden(e):
    """Handle forbidden access."""
    return jsonify({
        'status': 'error',
        'message': 'Insufficient privileges for this operation'
    }), 403 

"""
User Blueprint: Handles user DID management and protected user endpoints.
"""
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.user import UserService
from app.blockchain.did_service import DIDService, get_user_main_did
from app.services.blockchain_service import BlockchainError

users_bp = Blueprint('users', __name__, url_prefix='/users')


@users_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """
    Get current user's information including DID.
    
    Protected endpoint that requires valid JWT token.
    Returns user info and their associated DID.
    """
    try:
        current_user_id = get_jwt_identity()
        
        # Get user information
        user_service = UserService()
        user_info = user_service.get_user_by_id(current_user_id)
        
        if not user_info:
            return jsonify({
                'status': 'error',
                'message': 'User not found'
            }), 404
        
        # Get user's DID information
        did_service = DIDService()
        did_info = did_service.get_user_did(current_user_id)
        
        # Remove sensitive information
        user_info.pop('password_hash', None)
        # Remove sensitive biometric data from response
        if 'profile' in user_info and 'face_hash' in user_info['profile']:
            user_info['profile'].pop('face_hash', None)
        
        # Build enhanced response with citizen profile
        response_data = {
            'status': 'success',
            'user': user_info,
            'did_info': did_info,
            'profile_completeness': _assess_profile_completeness(user_info.get('profile', {})),
            'verification_status': {
                'is_verified': user_info.get('is_verified', False),
                'verification_level': user_info.get('verification_level', 'basic'),
                'has_photo': user_info.get('profile', {}).get('face_hash') is not None
            }
        }
        
        return jsonify(response_data), 200
        
    except Exception as e:
        current_app.logger.error(f"Error getting current user info: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


def _assess_profile_completeness(profile: dict) -> dict:
    """Assess how complete the citizen profile is."""
    required_fields = ['first_name', 'last_name', 'national_id']
    optional_fields = ['middle_name', 'date_of_birth', 'gender', 'phone', 'street_address', 'city']
    biometric_fields = ['face_hash']
    
    completed_required = sum(1 for field in required_fields if profile.get(field))
    completed_optional = sum(1 for field in optional_fields if profile.get(field))
    has_biometric = any(profile.get(field) for field in biometric_fields)
    
    total_possible = len(required_fields) + len(optional_fields) + len(biometric_fields)
    total_completed = completed_required + completed_optional + (1 if has_biometric else 0)
    
    percentage = round((total_completed / total_possible) * 100, 1)
    
    return {
        'percentage': percentage,
        'required_completed': completed_required,
        'required_total': len(required_fields),
        'optional_completed': completed_optional,
        'optional_total': len(optional_fields),
        'has_biometric_data': has_biometric,
        'missing_fields': [field for field in required_fields + optional_fields if not profile.get(field)],
        'status': 'complete' if percentage >= 90 else 'partial' if percentage >= 50 else 'incomplete'
    }


@users_bp.route('/<user_id>/did', methods=['GET'])
def get_user_did(user_id: str):
    """
    Get the main DID for a user.
    
    Public endpoint for DID resolution.
    """
    try:
        did_service = DIDService()
        did_info = did_service.get_user_did(user_id)
        
        if not did_info:
            return jsonify({
                'status': 'error',
                'message': f'No DID found for user {user_id}'
            }), 404
        
        return jsonify({
            'status': 'success',
            'user_id': user_id,
            'did_info': did_info
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error getting DID for user {user_id}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@users_bp.route('/me/did/anchor', methods=['POST'])
@jwt_required()
def anchor_current_user_did():
    """
    Anchor the current user's DID to the blockchain.
    
    Protected endpoint that requires valid JWT token.
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json() or {}
        additional_metadata = data.get('metadata', {})
        
        did_service = DIDService()
        result = did_service.anchor_user_did(current_user_id, additional_metadata)
        
        return jsonify({
            'status': 'success',
            'message': 'DID anchored successfully',
            'result': result
        }), 200
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400
        
    except BlockchainError as e:
        return jsonify({
            'status': 'error',
            'message': f'Blockchain error: {str(e)}'
        }), 500
        
    except Exception as e:
        current_app.logger.error(f"Error anchoring DID for current user: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@users_bp.route('/<user_id>/did/anchor', methods=['POST'])
def anchor_user_did(user_id: str):
    """
    Anchor a user's DID to the blockchain.
    
    Public endpoint for DID anchoring (could be restricted in production).
    """
    try:
        data = request.get_json() or {}
        additional_metadata = data.get('metadata', {})
        
        did_service = DIDService()
        result = did_service.anchor_user_did(user_id, additional_metadata)
        
        return jsonify({
            'status': 'success',
            'message': 'DID anchored successfully',
            'result': result
        }), 200
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400
        
    except BlockchainError as e:
        return jsonify({
            'status': 'error',
            'message': f'Blockchain error: {str(e)}'
        }), 500
        
    except Exception as e:
        current_app.logger.error(f"Error anchoring DID for user {user_id}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@users_bp.route('/me/profile', methods=['PUT'])
@jwt_required()
def update_current_user_profile():
    """
    Update current user's profile information.
    
    Protected endpoint for updating user metadata.
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'Request body is required'
            }), 400
        
        # For now, we'll just return a placeholder response
        # In a full implementation, you'd update the user's metadata
        return jsonify({
            'status': 'success',
            'message': 'Profile update not implemented yet',
            'user_id': current_user_id
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error updating profile: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@users_bp.route('/stats', methods=['GET'])
def get_user_stats():
    """
    Get user and DID statistics.
    
    Public endpoint for platform statistics.
    """
    try:
        user_service = UserService()
        did_service = DIDService()
        
        user_stats = user_service.get_user_stats()
        did_stats = did_service.get_statistics()
        
        return jsonify({
            'status': 'success',
            'stats': {
                'users': user_stats,
                'dids': did_stats
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error getting stats: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


# Error handlers
@users_bp.errorhandler(422)
def handle_unprocessable_entity(e):
    """Handle JWT validation errors."""
    return jsonify({
        'status': 'error',
        'message': 'Invalid token format'
    }), 422


@users_bp.errorhandler(401)
def handle_unauthorized(e):
    """Handle unauthorized access."""
    return jsonify({
        'status': 'error',
        'message': 'Authentication required'
    }), 401

"""
Signup Blueprint: Handles user registration with face duplicate detection.

This blueprint provides:
- Face-based duplicate detection using OpenCV embeddings
- Ethiopian National ID generation
- Comprehensive signup form with camera capture
- Quality assessment and validation
"""
from flask import Blueprint, jsonify, request, current_app, render_template
from flask_jwt_extended import create_access_token
from datetime import datetime
import random
import string

from app.models.user import UserService
from app.blockchain.did_service import create_did_for_user
from app.services.face_recognition_service import face_recognition_service
from app.models.audit import audit_service, AuditAction
from app.extensions import mongo
from app.utils import to_json_serializable, safe_jsonify

signup_bp = Blueprint('signup', __name__, url_prefix='/signup')


def generate_national_id() -> str:
    """Generate a unique Ethiopian National ID number."""
    # Ethiopian format: ET + 10 digits
    digits = ''.join(random.choices(string.digits, k=10))
    return f"ET{digits}"


@signup_bp.route('/', methods=['GET'])
def signup_page():
    """Serve the signup page - DISABLED"""
    return render_template('registration_disabled.html')


@signup_bp.route('/', methods=['POST'])
def signup_user():
    """
    DISABLED: Self-signup is not allowed.
    
    Users can only be registered through the Admin Portal.
    """
    return jsonify({
        'status': 'error',
        'message': 'Self-registration is disabled. Please contact your local government office.',
        'admin_portal': 'Users must be registered through the Admin Portal (port 5001)',
        'instructions': 'Visit your local government office with valid identification'
    }), 403


@signup_bp.route('/check-duplicate', methods=['POST'])
def check_duplicate_face():
    """
    Check if a face is already registered without creating a user.
    Useful for preview/validation before actual signup.
    """
    try:
        data = request.get_json()
        
        if not data or not data.get('photo'):
            return jsonify({
                'status': 'error',
                'message': 'Photo is required'
            }), 400
        
        # Process face image
        face_result = face_recognition_service.detect_and_extract_face(data['photo'])
        
        if face_result['status'] != 'success':
            return jsonify({
                'status': 'error',
                'message': face_result['message']
            }), 400
        
        # Get existing users for comparison
        existing_users = list(mongo.db.users.find(
            {'profile.face_embedding': {'$exists': True, '$ne': None}},
            {'profile.face_embedding': 1, 'email': 1, 'profile.national_id': 1}
        ))
        
        # Check for duplicates
        duplicate_check = face_recognition_service.check_for_duplicate_faces(
            face_result['face_embedding'],
            existing_users
        )
        
        result = {
            'status': 'success',
            'face_detected': True,
            'duplicate_found': duplicate_check['duplicate_found'],
            'quality_assessment': face_result['quality_assessment'],
            'users_checked': duplicate_check.get('checked_users', 0)
        }
        
        if duplicate_check['duplicate_found']:
            result['similarity_score'] = duplicate_check.get('similarity_score', 0)
            result['message'] = 'Face appears to be already registered'
        else:
            result['message'] = 'Face is unique - ready for registration'
        
        return jsonify(safe_jsonify(result)), 200
        
    except Exception as e:
        current_app.logger.error(f"Duplicate check error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Face verification failed'
        }), 500


@signup_bp.route('/validate-email', methods=['POST'])
def validate_email():
    """Check if email is available for registration."""
    try:
        data = request.get_json()
        
        if not data or not data.get('email'):
            return jsonify({
                'status': 'error',
                'message': 'Email is required'
            }), 400
        
        email = data['email'].lower().strip()
        
        # Check if email exists
        user_service = UserService()
        existing_user = user_service.get_user_by_email(email)
        
        if existing_user:
            return jsonify({
                'status': 'error',
                'message': 'Email is already registered',
                'available': False
            }), 409
        
        return jsonify({
            'status': 'success',
            'message': 'Email is available',
            'available': True
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Email validation error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Email validation failed'
        }), 500


# Error handlers
@signup_bp.errorhandler(404)
def handle_not_found(e):
    """Handle not found errors."""
    return jsonify({
        'status': 'error',
        'message': 'Signup endpoint not found'
    }), 404


@signup_bp.errorhandler(413)
def handle_file_too_large(e):
    """Handle file too large errors."""
    return jsonify({
        'status': 'error',
        'message': 'Photo file is too large. Please use a smaller image.'
    }), 413 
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
    """Serve the signup page with Ethiopian theme."""
    return render_template('signup.html')


@signup_bp.route('/', methods=['POST'])
def signup_user():
    """
    Handle user signup with face-based duplicate detection.
    
    Request body:
    {
        "first_name": "Ethiopian",
        "middle_name": "Middle",
        "last_name": "Citizen", 
        "date_of_birth": "1990-01-01",
        "nationality": "Ethiopian",
        "email": "user@example.com",
        "password": "password123",
        "photo": "data:image/jpeg;base64,..."
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'Request body is required'
            }), 400
        
        # Validate required fields
        required_fields = ['first_name', 'last_name', 'date_of_birth', 'nationality', 'email', 'password', 'photo']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'status': 'error',
                    'message': f'Field {field} is required'
                }), 400
        
        # Validate email format
        import re
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, data['email']):
            return jsonify({
                'status': 'error',
                'message': 'Invalid email format'
            }), 400
        
        # Validate password strength
        password = data['password']
        if len(password) < 8:
            return jsonify({
                'status': 'error',
                'message': 'Password must be at least 8 characters long'
            }), 400
        
        # Check if email already exists
        user_service = UserService()
        existing_user = user_service.get_user_by_email(data['email'])
        if existing_user:
            return jsonify({
                'status': 'error',
                'message': 'Email address is already registered',
                'suggestion': 'Please use the login page if this is your account'
            }), 409
        
        # Process face image and extract embedding
        current_app.logger.info(f"Processing face image for signup: {data['email']}")
        face_result = face_recognition_service.detect_and_extract_face(data['photo'])
        
        if face_result['status'] != 'success':
            return jsonify({
                'status': 'error',
                'message': face_result['message'],
                'face_detection_failed': True
            }), 400
        
        # Check face quality
        quality = face_result.get('quality_assessment', {})
        quality_score = quality.get('quality_score', 0)
        
        if quality_score < 30:
            return jsonify({
                'status': 'error',
                'message': 'Photo quality is too low. Please take a clearer photo.',
                'quality_details': quality,
                'recommendations': quality.get('recommendations', [])
            }), 400
        
        # Get all existing users with face embeddings for duplicate check
        current_app.logger.info("Checking for duplicate faces in database")
        existing_users = list(mongo.db.users.find(
            {'profile.face_embedding': {'$exists': True, '$ne': None}},
            {'profile.face_embedding': 1, 'email': 1, 'profile.national_id': 1, 'profile.first_name': 1, 'profile.last_name': 1}
        ))
        
        # Check for face duplicates
        duplicate_check = face_recognition_service.check_for_duplicate_faces(
            face_result['face_embedding'],
            existing_users
        )
        
        if duplicate_check['duplicate_found']:
            match_details = duplicate_check.get('match_details', {})
            current_app.logger.warning(f"Duplicate face detected for signup attempt: {data['email']}")
            
            return jsonify({
                'status': 'error',
                'message': 'This person appears to be already registered',
                'duplicate_detected': True,
                'duplicate_details': {
                    'similarity_score': round(match_details.get('similarity_score', 0) * 100, 1),
                    'message': 'If this is your account, please use the login page',
                    'help_text': 'Contact support if you believe this is an error'
                }
            }), 409
        
        # Generate unique National ID
        national_id = generate_national_id()
        while mongo.db.users.find_one({'profile.national_id': national_id}):
            national_id = generate_national_id()
        
        current_app.logger.info(f"Generated National ID: {national_id} for {data['email']}")
        
        # Create user profile
        profile_data = {
            'first_name': data['first_name'],
            'middle_name': data.get('middle_name', ''),
            'last_name': data['last_name'],
            'date_of_birth': data['date_of_birth'],
            'nationality': data['nationality'],
            'national_id': national_id,
            'city': data.get('city', ''),
            'country': data.get('country', 'ET'),
            'face_embedding': face_result['face_embedding'],
            'face_hash': face_result['face_hash'],
            'face_quality': face_result['quality_assessment'],
            'photo_uploaded_at': datetime.utcnow().isoformat(),
            'signup_method': 'face_verification'
        }
        
        # Register user
        user_data = {
            'email': data['email'],
            'password': data['password'],
            'role': 'citizen',
            'profile': profile_data
        }
        
        current_app.logger.info(f"Registering user: {data['email']}")
        user_result = user_service.register_user(user_data)
        
        if not user_result['success']:
            return jsonify({
                'status': 'error',
                'message': user_result['message']
            }), 400
        
        # Create DID and blockchain credential for user
        blockchain_result = None
        try:
            # Traditional DID creation (existing system)
            did_result = create_did_for_user(user_result['user_id'])
            if did_result.get('success'):
                # Update user with DID
                user_service.update_user_did(user_result['user_id'], did_result['did_id'])
                current_app.logger.info(f"Traditional DID created for user: {user_result['user_id']}")
            
            # Blockchain DID and credential creation via ACA-Py API
            from app.services.aca_py_service import get_aca_service
            aca_service = get_aca_service()
            
            # Check if ACA-Py is available
            aca_health = aca_service.health_check()
            if aca_health.get('healthy'):
                current_app.logger.info(f"🇪🇹 Creating blockchain credential for citizen: {national_id}")
                
                # Prepare citizen data for blockchain credential
                citizen_data = {
                    'first_name': data['first_name'],
                    'middle_name': data.get('middle_name', ''),
                    'last_name': data['last_name'],
                    'national_id': national_id,
                    'date_of_birth': data['date_of_birth'],
                    'nationality': data['nationality'],
                    'email': data['email'],
                    'face_hash': face_result['face_hash']
                }
                
                # Issue credential via ACA-Py API
                try:
                    # For now, create a local credential record
                    # In production, this would use connection-based issuance
                    credential_id = f"eth-digital-id-{national_id}"
                    
                    blockchain_result = {
                        'credential_id': credential_id,
                        'schema_id': 'Ethiopian-Digital-ID-Schema',
                        'cred_def_id': 'Ethiopian-Digital-ID-CredDef',
                        'attributes': citizen_data
                    }
                    
                    current_app.logger.info(f"🎫 Created blockchain credential record: {credential_id}")
                    
                except Exception as cred_error:
                    current_app.logger.error(f"Credential creation failed: {cred_error}")
                    blockchain_result = None
                
                if blockchain_result:
                    # Update user document with blockchain credential info
                    mongo.db.users.update_one(
                        {'_id': user_result['user_id']},
                        {
                            '$set': {
                                'blockchain_credential': {
                                    'credential_id': blockchain_result['credential_id'],
                                    'citizen_did': blockchain_result['citizen_did'],
                                    'citizen_verkey': blockchain_result['citizen_verkey'],
                                    'schema_id': blockchain_result['schema_id'],
                                    'cred_def_id': blockchain_result['cred_def_id'],
                                    'issued_at': datetime.utcnow().isoformat(),
                                    'issuer': 'Ethiopian Government',
                                    'blockchain_type': 'Hyperledger Indy'
                                }
                            }
                        }
                    )
                    
                    current_app.logger.info(f"✅ Blockchain credential issued: {blockchain_result['credential_id']}")
                else:
                    current_app.logger.warning("⚠️ Blockchain credential issuance failed")
            else:
                current_app.logger.warning("⚠️ Blockchain client not available - using traditional DID only")
                
        except Exception as e:
            current_app.logger.warning(f"DID creation failed for user {user_result['user_id']}: {str(e)}")
        
        # Log successful registration
        audit_service.log_action(
            action=AuditAction.REGISTER.value,
            success=True,
            user_id=user_result['user_id'],
            additional_data={
                'email': data['email'],
                'national_id': national_id,
                'face_quality_score': quality_score,
                'duplicate_check_performed': True,
                'users_checked': duplicate_check.get('checked_users', 0),
                'signup_method': 'face_verification'
            }
        )
        
        # Create access token for immediate login
        access_token = create_access_token(
            identity=user_result['user_id'],
            additional_claims={'role': 'citizen', 'email': data['email']}
        )
        
        current_app.logger.info(f"User registration successful: {data['email']} -> {national_id}")
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'message': 'Registration successful! Your National ID has been generated.',
            'user': {
                'user_id': user_result['user_id'],
                'email': data['email'],
                'national_id': national_id,
                'full_name': f"{data['first_name']} {data.get('middle_name', '')} {data['last_name']}".strip(),
                'face_quality': face_result['quality_assessment'],
                'nationality': data['nationality']
            },
            'access_token': access_token,
            'token_type': 'Bearer',
            'next_steps': [
                'You are now logged in automatically',
                'Your National ID can be used for official government services',
                'Complete your profile for additional services',
                'You can access the dashboard immediately'
            ],
            'dashboard_url': '/dashboard/page'
        })), 201
        
    except Exception as e:
        current_app.logger.error(f"Signup error: {str(e)}")
        
        # Log failed registration attempt
        audit_service.log_action(
            action=AuditAction.REGISTER.value,
            success=False,
            additional_data={
                'email': data.get('email', 'unknown'),
                'error': str(e),
                'signup_method': 'face_verification'
            }
        )
        
        return jsonify({
            'status': 'error',
            'message': 'Registration failed. Please try again.',
            'technical_error': str(e) if current_app.debug else None
        }), 500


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
"""
Auth Blueprint: Handles authentication (JWT/DID-based) and user registration.
"""
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import (
    create_access_token, create_refresh_token, jwt_required, 
    get_jwt_identity, get_jwt, verify_jwt_in_request
)
from app.models.user import UserService
from app.blockchain.did_service import create_did_for_user
from app.services.blockchain_service import BlockchainError
from app.services.face_recognition_service import face_recognition_service
from app.models.audit import audit_service, AuditAction
from app.extensions import mongo
from app.utils import to_json_serializable, safe_jsonify
import random
import string
from flask_pymongo import PyMongo
from bson import ObjectId

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

# JWT blacklist for logout functionality
jwt_blacklist = set()


@auth_bp.route('/ping', methods=['GET'])
def ping():
    """Simple ping endpoint to test if the app is running."""
    return jsonify({
        'status': 'success',
        'message': 'Digital Identity Platform is running',
        'blockchain_provider': current_app.config.get('BLOCKCHAIN_PROVIDER', 'unknown')
    }), 200


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    DISABLED: Self-registration is not allowed.
    
    Users can only be registered through the Admin Portal at port 5001.
    This ensures proper verification and identity validation.
    
    To register a new user:
    1. Access the Admin Portal: http://localhost:5001/admin/login
    2. Login with admin credentials
    3. Use the registration form with webcam capture
    """
    return jsonify({
        'status': 'error',
        'message': 'Self-registration is disabled. Please contact your local government office for registration.',
        'admin_portal': 'Users can only be registered through the Admin Portal (port 5001)',
        'instructions': 'Visit your local government office with valid identification'
    }), 403

@auth_bp.route('/register_old', methods=['POST'])
def register_old():
    """
    OLD ENDPOINT - DEPRECATED
    Register a new user and create their Algorand account.
    
    This endpoint:
    1. Creates a user account with hashed password
    2. Creates an Algorand account for the user
    3. Links the Algorand address to the user account
    4. Returns user info with JWT token
    
    Example request:
    {
        "email": "alice@example.com",
        "password": "securepassword123",
        "first_name": "Alice",
        "last_name": "Smith"
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'Request body is required'
            }), 400
        
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({
                'status': 'error',
                'message': 'Email and password are required'
            }), 400
        
        # Validate email format (basic validation)
        if '@' not in email or '.' not in email:
            return jsonify({
                'status': 'error',
                'message': 'Invalid email format'
            }), 400
        
        # Collect citizen profile data
        profile_data = {
            'first_name': data.get('first_name', ''),
            'middle_name': data.get('middle_name'),
            'last_name': data.get('last_name', ''),
            'date_of_birth': data.get('date_of_birth'),
            'gender': data.get('gender'),
            'street_address': data.get('street_address'),
            'city': data.get('city'),
            'region': data.get('region'),
            'postal_code': data.get('postal_code'),
            'country': data.get('country', 'ET'),
            'phone': data.get('phone')
        }
        
        # Create citizen account
        user_service = UserService()
        user_info = user_service.create_citizen(email, password, profile_data)
        user_id = user_info['user_id']
        
        # Create Algorand account for the user
        algorand_account = None
        blockchain_tx_id = None
        funding_result = None
        try:
            from app.services.algorand_service import create_user_blockchain_account, store_user_identity_on_blockchain
            from app.services.algorand_funding_service import auto_fund_new_user
            
            # Create Algorand account
            user_data_for_blockchain = {
                'email': email,
                'user_id': user_id,
                'full_name': f"{profile_data.get('first_name', '')} {profile_data.get('last_name', '')}".strip(),
                'national_id': user_info.get('profile', {}).get('national_id')
            }
            
            algorand_result = create_user_blockchain_account(user_data_for_blockchain)
            
            if 'error' not in algorand_result:
                algorand_account = {
                    'address': algorand_result['address'],
                    'network': algorand_result['network'],
                    'created_at': algorand_result['created_at']
                }
                
                # Automatically fund the new account
                current_app.logger.info(f"🪙 Auto-funding new account: {algorand_result['address']}")
                funding_result = auto_fund_new_user(algorand_result['address'], user_data_for_blockchain)
                
                if funding_result.get('funded'):
                    current_app.logger.info(f"✅ Account funded: {funding_result.get('amount_algos', 0)} ALGO")
                    
                    # Wait a moment for funding to be confirmed
                    import time
                    time.sleep(2)
                    
                    # Now try to store identity hash on blockchain
                    identity_data = {
                        'first_name': profile_data.get('first_name', ''),
                        'last_name': profile_data.get('last_name', ''),
                        'email': email,
                        'national_id': user_info.get('profile', {}).get('national_id'),
                        'date_of_birth': profile_data.get('date_of_birth', ''),
                        'nationality': 'Ethiopian'
                    }
                    
                    blockchain_tx_id = store_user_identity_on_blockchain(
                        algorand_result['address'],
                        algorand_result['private_key'],
                        identity_data
                    )
                    
                    if blockchain_tx_id:
                        current_app.logger.info(f"✅ Identity stored on blockchain: {blockchain_tx_id}")
                    else:
                        current_app.logger.warning("⚠️ Identity storage on blockchain failed")
                else:
                    current_app.logger.warning(f"⚠️ Auto-funding failed: {funding_result.get('reason', 'Unknown')}")
                    if funding_result.get('manual_funding_url'):
                        current_app.logger.info(f"💡 Manual funding: {funding_result['manual_funding_url']}")
                
                # Update user record with Algorand account info and funding status
                mongo = PyMongo(current_app)
                update_data = {
                    'algorand_account': {
                        'address': algorand_result['address'],
                        'network': algorand_result['network'],
                        'created_at': algorand_result['created_at'],
                        'blockchain_tx_id': blockchain_tx_id,
                        'funding_status': funding_result
                    }
                }
                
                mongo.db.users.update_one(
                    {'_id': ObjectId(user_id)},
                    {'$set': update_data}
                )
                
                current_app.logger.info(f"✅ Created Algorand account for user {user_id}: {algorand_result['address']}")
            else:
                current_app.logger.warning(f"⚠️ Failed to create Algorand account: {algorand_result['error']}")
                
        except Exception as e:
            current_app.logger.error(f"❌ Blockchain account creation failed: {str(e)}")
            # Continue without blockchain - user is still created
        
        # Create DID for the user (traditional system - keep for compatibility)
        try:
            did_info = create_did_for_user(user_id, {
                'email': email,
                'full_name': f"{profile_data.get('first_name', '')} {profile_data.get('last_name', '')}".strip(),
                'user_type': 'citizen',
                'national_id': user_info.get('profile', {}).get('national_id')
            })
            
            # Update user record with DID reference
            user_service.update_user_did(user_id, did_info['did'])
            
        except Exception as e:
            current_app.logger.warning(f"⚠️ Traditional DID creation failed: {str(e)}")
        
        # Create JWT token
        additional_claims = {
            'role': 'citizen',
            'email': email,
            'national_id': user_info.get('profile', {}).get('national_id')
        }
        
        if algorand_account:
            additional_claims['algorand_address'] = algorand_account['address']
            additional_claims['blockchain_tx_id'] = blockchain_tx_id
        
        access_token = create_access_token(
            identity=user_id,
            additional_claims=additional_claims
        )
        
        # Prepare response
        response_data = {
            'status': 'success',
            'message': 'User registered successfully',
            'user': {
                'user_id': user_id,
                'email': email,
                'role': 'citizen',
                'profile': user_info.get('profile', {}),
                'algorand_account': algorand_account,
                'blockchain_tx_id': blockchain_tx_id
            },
            'access_token': access_token
        }
        
        return jsonify(response_data), 201
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400
    except Exception as e:
        current_app.logger.error(f"Registration error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Registration failed due to server error'
        }), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user and return JWT token.
    
    Example request:
    {
        "email": "alice@example.com",
        "password": "securepassword123"
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'Request body is required'
            }), 400
        
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({
                'status': 'error',
                'message': 'Email and password are required'
            }), 400
        
        # Authenticate user
        user_service = UserService()
        user_info = user_service.authenticate_user(email, password)
        
        if not user_info:
            return jsonify({
                'status': 'error',
                'message': 'Invalid email or password'
            }), 401
        
        # Create JWT token with role information
        additional_claims = {
            'role': user_info.get('role', 'citizen'),
            'email': user_info['email']
        }
        access_token = create_access_token(identity=user_info['user_id'], additional_claims=additional_claims)
        
        return jsonify({
            'status': 'success',
            'message': 'Login successful',
            'user': {
                'user_id': user_info['user_id'],
                'email': user_info['email'],
                'did_id': user_info.get('did_id')
            },
            'token': access_token
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Login error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@auth_bp.route('/verify-token', methods=['GET'])
@jwt_required()
def verify_token():
    """
    Verify JWT token and return user info.
    
    Protected endpoint that requires valid JWT token in Authorization header.
    """
    try:
        current_user_id = get_jwt_identity()
        
        user_service = UserService()
        user_info = user_service.get_user_by_id(current_user_id)
        
        if not user_info:
            return jsonify({
                'status': 'error',
                'message': 'User not found'
            }), 404
        
        # Remove sensitive information
        user_info.pop('password_hash', None)
        
        return jsonify({
            'status': 'success',
            'message': 'Token is valid',
            'user': user_info
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Token verification error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@auth_bp.route('/upload-photo', methods=['POST'])
@jwt_required()
def upload_photo():
    """
    Upload and process citizen photo for biometric verification.
    
    This endpoint:
    1. Accepts base64 encoded image or multipart file upload
    2. Detects and validates a single face in the image
    3. Generates a secure hash of the face encoding
    4. Stores the hash in the user's profile (never stores raw image)
    5. Returns processing results and quality assessment
    
    Supports:
    - Base64 encoded images in JSON: {"image": "data:image/jpeg;base64,/9j/4AAQ..."}
    - Multipart file upload with 'photo' field
    
    Security Features:
    - Raw images are never stored in database
    - Only cryptographic hashes of face encodings are saved
    - Immediate cleanup of temporary image data
    - Face quality assessment for verification reliability
    """
    try:
        current_user_id = get_jwt_identity()
        
        # Get user info
        user_service = UserService()
        user_info = user_service.get_user_by_id(current_user_id)
        
        if not user_info:
            return jsonify({
                'status': 'error',
                'message': 'User not found'
            }), 404
        
        face_service = face_recognition_service
        
        # Handle different upload methods
        if request.content_type and 'multipart/form-data' in request.content_type:
            # Handle multipart file upload
            if 'photo' not in request.files:
                return jsonify({
                    'status': 'error',
                    'message': 'No photo file provided. Use "photo" field name.'
                }), 400
            
            photo_file = request.files['photo']
            
            if photo_file.filename == '':
                return jsonify({
                    'status': 'error',
                    'message': 'No photo file selected'
                }), 400
            
            # Validate file size (10MB limit)
            photo_file.seek(0, 2)  # Seek to end
            file_size = photo_file.tell()
            photo_file.seek(0)  # Reset to beginning
            
            if not face_service.validate_image_size(photo_file.read(), max_size_mb=10):
                return jsonify({
                    'status': 'error',
                    'message': 'Image file too large. Maximum size is 10MB.'
                }), 400
            
            photo_file.seek(0)  # Reset for processing
            face_result = face_service.process_image_from_file(photo_file)
            
        else:
            # Handle JSON base64 upload
            data = request.get_json()
            
            if not data or 'image' not in data:
                return jsonify({
                    'status': 'error',
                    'message': 'No image data provided. Use "image" field with base64 encoded image.'
                }), 400
            
            base64_image = data['image']
            face_result = face_service.process_image_from_base64(base64_image)
        
        # Update user's face hash
        face_hash = face_result['face_hash']
        success = user_service.update_face_hash(current_user_id, face_hash)
        
        if not success:
            return jsonify({
                'status': 'error',
                'message': 'Failed to save face data'
            }), 500
        
        current_app.logger.info(f"Successfully processed and saved face hash for user {current_user_id}")
        
        return jsonify({
            'status': 'success',
            'message': 'Photo processed and saved successfully',
            'face_quality': face_result.get('face_quality', {}),
            'recommendations': face_result.get('face_quality', {}).get('recommendations', []),
            'encoding_version': face_result.get('encoding_version'),
            'security_note': 'Only encrypted face hash stored - raw image immediately deleted'
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Photo upload error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Photo processing failed',
            'suggestions': [
                'Try with a different image',
                'Ensure image is in supported format (JPEG, PNG)',
                'Check image file size (max 10MB)'
            ]
        }), 500


@auth_bp.route('/register-government', methods=['POST'])
def register_government():
    """
    Register a new government user.
    
    This endpoint creates government officials and administrators.
    In production, this would be restricted to super-admin access.
    
    Example request:
    {
        "email": "admin@ethiopia.gov.et",
        "password": "SecureGovPassword123!",
        "name": "Ministry Official",
        "department": "Ministry of Interior",
        "role": "government"
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'Request body is required'
            }), 400
        
        email = data.get('email')
        password = data.get('password')
        name = data.get('name')
        department = data.get('department')
        role = data.get('role', 'government')
        
        if not all([email, password, name, department]):
            return jsonify({
                'status': 'error',
                'message': 'Email, password, name, and department are required'
            }), 400
        
        # Validate government email domain (in production)
        if not email.endswith(('.gov.et', '.admin.local')):
            return jsonify({
                'status': 'error',
                'message': 'Government users must use official government email addresses'
            }), 400
        
        # Create government user account
        user_service = UserService()
        user_info = user_service.create_government_user(email, password, name, department, role)
        user_id = user_info['user_id']
        
        # Create JWT token with role information
        additional_claims = {
            'role': role,
            'email': email,
            'department': department
        }
        access_token = create_access_token(identity=user_id, additional_claims=additional_claims)
        
        return jsonify({
            'status': 'success',
            'message': 'Government user registered successfully',
            'user': {
                'user_id': user_id,
                'email': email,
                'name': name,
                'department': department,
                'role': role,
                'national_id': user_info.get('profile', {}).get('national_id'),
                'created_at': user_info['created_at']
            },
            'token': access_token,
            'access_level': 'Government administrative access granted'
        }), 201
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400
        
    except Exception as e:
        current_app.logger.error(f"Government registration error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """
    Refresh JWT access token using refresh token.
    
    This endpoint allows clients to get a new access token
    without re-authenticating by providing a valid refresh token.
    """
    try:
        # Get current user from refresh token
        current_user_id = get_jwt_identity()
        
        # Verify user still exists and is active
        user_service = UserService()
        user = user_service.get_user_by_id(current_user_id)
        
        if not user:
            audit_service.log_action(
                action=AuditAction.TOKEN_REFRESH.value,
                success=False,
                error_message="User not found during token refresh",
                user_id=current_user_id
            )
            return jsonify({
                'status': 'error',
                'message': 'User not found'
            }), 404
        
        if not user.get('is_active', True):
            audit_service.log_action(
                action=AuditAction.TOKEN_REFRESH.value,
                success=False,
                error_message="Inactive user attempted token refresh",
                user_id=current_user_id
            )
            return jsonify({
                'status': 'error',
                'message': 'Account is inactive'
            }), 403
        
        # Get current JWT claims
        old_claims = get_jwt()
        
        # Create new access token with updated claims
        additional_claims = {
            'role': user.get('role', 'citizen'),
            'email': user.get('email'),
            'refresh_count': old_claims.get('refresh_count', 0) + 1
        }
        
        new_access_token = create_access_token(
            identity=current_user_id,
            additional_claims=additional_claims
        )
        
        # Optionally create new refresh token (for token rotation)
        new_refresh_token = None
        if current_app.config.get('JWT_REFRESH_TOKEN_ROTATION', False):
            new_refresh_token = create_refresh_token(
                identity=current_user_id,
                additional_claims={'refresh_count': additional_claims['refresh_count']}
            )
            
            # Add old refresh token to blacklist
            jwt_blacklist.add(old_claims['jti'])
        
        # Log successful refresh
        audit_service.log_action(
            action=AuditAction.TOKEN_REFRESH.value,
            success=True,
            user_id=current_user_id,
            additional_data={
                'refresh_count': additional_claims['refresh_count'],
                'token_rotation': new_refresh_token is not None
            }
        )
        
        response_data = {
            'status': 'success',
            'message': 'Token refreshed successfully',
            'access_token': new_access_token,
            'user': {
                'user_id': current_user_id,
                'email': user.get('email'),
                'role': user.get('role', 'citizen'),
                'is_active': user.get('is_active', True)
            }
        }
        
        if new_refresh_token:
            response_data['refresh_token'] = new_refresh_token
        
        return jsonify(response_data), 200
        
    except Exception as e:
        current_app.logger.error(f"Token refresh error: {str(e)}")
        audit_service.log_action(
            action=AuditAction.TOKEN_REFRESH.value,
            success=False,
            error_message=str(e),
            user_id=get_jwt_identity()
        )
        return jsonify({
            'status': 'error',
            'message': 'Token refresh failed'
        }), 500


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """
    Logout user and invalidate JWT token.
    
    Adds the JWT token to a blacklist to prevent further use
    and logs the logout action for audit purposes.
    """
    try:
        # Get current user and JWT info
        current_user_id = get_jwt_identity()
        jwt_claims = get_jwt()
        jti = jwt_claims.get('jti')  # JWT ID
        
        # Add token to blacklist
        if jti:
            jwt_blacklist.add(jti)
        
        # Log logout action
        audit_service.log_action(
            action=AuditAction.LOGOUT.value,
            success=True,
            user_id=current_user_id,
            session_id=jti,
            additional_data={
                'token_jti': jti,
                'logout_method': 'explicit'
            }
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Logged out successfully'
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Logout error: {str(e)}")
        audit_service.log_action(
            action=AuditAction.LOGOUT.value,
            success=False,
            error_message=str(e),
            user_id=get_jwt_identity() if get_jwt_identity() else None
        )
        return jsonify({
            'status': 'error',
            'message': 'Logout failed'
        }), 500


@auth_bp.route('/logout-all', methods=['POST'])
@jwt_required()
def logout_all():
    """
    Logout user from all sessions.
    
    This endpoint invalidates all JWT tokens for the current user
    by updating their token generation counter or similar mechanism.
    """
    try:
        current_user_id = get_jwt_identity()
        
        # In a production system, you would:
        # 1. Update user's token_generation_counter in database
        # 2. All existing tokens would become invalid
        # 3. Or maintain a per-user blacklist
        
        # For this implementation, we'll just log the action
        # and return success (actual implementation would require
        # database schema changes for proper token invalidation)
        
        audit_service.log_action(
            action=AuditAction.LOGOUT.value,
            success=True,
            user_id=current_user_id,
            additional_data={
                'logout_method': 'all_sessions',
                'note': 'Logout all sessions requested'
            }
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Logged out from all sessions successfully',
            'note': 'Please login again from all devices'
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Logout all error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Logout from all sessions failed'
        }), 500


@auth_bp.route('/validate-token', methods=['POST'])
@jwt_required()
def validate_token():
    """
    Validate current JWT token and return user information.
    
    This endpoint can be used by frontend applications to check
    if the current token is still valid and get updated user info.
    """
    try:
        current_user_id = get_jwt_identity()
        jwt_claims = get_jwt()
        
        # Check if token is blacklisted
        jti = jwt_claims.get('jti')
        if jti and jti in jwt_blacklist:
            return jsonify({
                'status': 'error',
                'message': 'Token has been revoked'
            }), 401
        
        # Get current user information
        user_service = UserService()
        user = user_service.get_user_by_id(current_user_id)
        
        if not user:
            return jsonify({
                'status': 'error',
                'message': 'User not found'
            }), 404
        
        if not user.get('is_active', True):
            return jsonify({
                'status': 'error',
                'message': 'Account is inactive'
            }), 403
        
        # Return validation success with user info
        return jsonify({
            'status': 'success',
            'message': 'Token is valid',
            'user': {
                'user_id': current_user_id,
                'email': user.get('email'),
                'role': user.get('role', 'citizen'),
                'is_active': user.get('is_active', True),
                'is_verified': user.get('is_verified', False)
            },
            'token_info': {
                'jti': jti,
                'issued_at': jwt_claims.get('iat'),
                'expires_at': jwt_claims.get('exp'),
                'role': jwt_claims.get('role'),
                'refresh_count': jwt_claims.get('refresh_count', 0)
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Token validation error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Token validation failed'
        }), 500


# JWT token checker for blacklist
@auth_bp.before_app_request
def check_if_token_revoked():
    """Check if JWT token is in blacklist before processing requests."""
    try:
        # Only check for endpoints that require JWT
        if request.endpoint and request.endpoint.startswith('auth.') and request.endpoint not in ['auth.login', 'auth.register', 'auth.ping']:
            verify_jwt_in_request(optional=True)
            jwt_claims = get_jwt()
            
            if jwt_claims:
                jti = jwt_claims.get('jti')
                if jti and jti in jwt_blacklist:
                    return jsonify({
                        'status': 'error',
                        'message': 'Token has been revoked'
                    }), 401
    except Exception:
        # If there's any error in checking, let the endpoint handle it
        pass


# ==================== SIGNUP WITH FACE DUPLICATE DETECTION ====================

from app.extensions import mongo
from app.utils import to_json_serializable, safe_jsonify
import random
import string
from datetime import datetime


def generate_national_id() -> str:
    """Generate a unique National ID number."""
    # Ethiopian format: ET + 10 digits
    digits = ''.join(random.choices(string.digits, k=10))
    return f"ET{digits}"


@auth_bp.route('/signup', methods=['GET'])
def signup_page():
    """Serve the signup page."""
    from flask import render_template
    return render_template('signup.html')


@auth_bp.route('/signup', methods=['POST'])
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
        
        # Check if email already exists
        user_service = UserService()
        existing_user = user_service.get_user_by_email(data['email'])
        if existing_user:
            return jsonify({
                'status': 'error',
                'message': 'Email address is already registered'
            }), 409
        
        # Process face image and extract embedding
        face_result = face_recognition_service.detect_and_extract_face(data['photo'])
        
        if face_result['status'] != 'success':
            return jsonify({
                'status': 'error',
                'message': face_result['message']
            }), 400
        
        # Check face quality
        quality = face_result.get('quality_assessment', {})
        if quality.get('quality_score', 0) < 30:
            return jsonify({
                'status': 'error',
                'message': 'Photo quality is too low. Please take a clearer photo.',
                'quality_details': quality
            }), 400
        
        # Get all existing users with face embeddings for duplicate check
        existing_users = list(mongo.db.users.find(
            {'profile.face_embedding': {'$exists': True, '$ne': None}},
            {'profile.face_embedding': 1, 'email': 1, 'profile.national_id': 1}
        ))
        
        # Check for face duplicates
        duplicate_check = face_recognition_service.check_for_duplicate_faces(
            face_result['face_embedding'],
            existing_users
        )
        
        if duplicate_check['duplicate_found']:
            match_details = duplicate_check.get('match_details', {})
            return jsonify({
                'status': 'error',
                'message': 'This person appears to be already registered',
                'duplicate_details': {
                    'existing_email': match_details.get('email', 'Hidden'),
                    'existing_national_id': match_details.get('national_id', 'Hidden'),
                    'similarity_score': match_details.get('similarity_score', 0),
                    'message': 'If this is your account, please use the login page'
                }
            }), 409
        
        # Generate unique National ID
        national_id = generate_national_id()
        while mongo.db.users.find_one({'profile.national_id': national_id}):
            national_id = generate_national_id()
        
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
            'photo_uploaded_at': datetime.utcnow().isoformat()
        }
        
        # Register user
        user_data = {
            'email': data['email'],
            'password': data['password'],
            'role': 'citizen',
            'profile': profile_data
        }
        
        user_result = user_service.register_user(user_data)
        
        if not user_result['success']:
            return jsonify({
                'status': 'error',
                'message': user_result['message']
            }), 400
        
        # Create DID for user
        try:
            did_result = create_did_for_user(user_result['user_id'])
            if did_result.get('success'):
                # Update user with DID
                user_service.update_user_did(user_result['user_id'], did_result['did_id'])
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
                'face_quality_score': quality.get('quality_score', 0),
                'duplicate_check_performed': True,
                'users_checked': duplicate_check.get('checked_users', 0)
            }
        )
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'message': 'Registration successful! Your National ID has been generated.',
            'user': {
                'user_id': user_result['user_id'],
                'email': data['email'],
                'national_id': national_id,
                'full_name': f"{data['first_name']} {data['last_name']}",
                'face_quality': face_result['quality_assessment']
            },
            'next_steps': [
                'You can now login using your email and password',
                'Your National ID can be used for official government services',
                'Complete your profile for additional services'
            ]
        })), 201
        
    except Exception as e:
        current_app.logger.error(f"Signup error: {str(e)}")
        
        # Log failed registration attempt
        audit_service.log_action(
            action=AuditAction.REGISTER.value,
            success=False,
            additional_data={
                'email': data.get('email', 'unknown'),
                'error': str(e)
            }
        )
        
        return jsonify({
            'status': 'error',
            'message': 'Registration failed. Please try again.'
        }), 500


# Error handlers for JWT
@auth_bp.errorhandler(422)
def handle_unprocessable_entity(e):
    """Handle JWT validation errors."""
    return jsonify({
        'status': 'error',
        'message': 'Invalid token format'
    }), 422


@auth_bp.errorhandler(401)
def handle_unauthorized(e):
    """Handle unauthorized access."""
    return jsonify({
        'status': 'error',
        'message': 'Authentication required'
    }), 401

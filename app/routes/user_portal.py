"""
User Portal Routes for Ethiopian Digital Identity System
Handles user authentication and dashboard access for end users.
"""
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
import bcrypt
from bson import ObjectId
from app.extensions import mongo
from datetime import datetime, timedelta

user_portal_bp = Blueprint('user_portal', __name__, url_prefix='/portal', template_folder='../templates')


@user_portal_bp.route('/login', methods=['GET'])
def login_page():
    """User login page"""
    return render_template('login.html')


@user_portal_bp.route('/login', methods=['POST'])
def login():
    """
    Handle user login
    
    Expected JSON:
    {
        "email": "user@example.com",
        "password": "password123"
    }
    """
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({
                'success': False,
                'error': 'Email and password are required'
            }), 400
        
        # Find user by email
        user = mongo.db.users.find_one({'email': email})
        
        if not user:
            return jsonify({
                'success': False,
                'error': 'Invalid email or password'
            }), 401
        
        # Verify password - FIX: Handle both string and bytes types
        password_hash = user['password_hash']
        if isinstance(password_hash, str):
            # If stored as string, encode it to bytes
            password_hash = password_hash.encode('utf-8')
        
        try:
            password_match = bcrypt.checkpw(password.encode('utf-8'), password_hash)
        except Exception as e:
            current_app.logger.error(f"Password check error: {e}")
            return jsonify({
                'success': False,
                'error': 'Invalid email or password'
            }), 401
        
        if not password_match:
            return jsonify({
                'success': False,
                'error': 'Invalid email or password'
            }), 401
        
        # Check if user is active
        if user.get('status') != 'active':
            return jsonify({
                'success': False,
                'error': 'Your account is not active. Please contact support.'
            }), 403
        
        # Create JWT token
        additional_claims = {
            'role': user.get('role', 'citizen'),
            'national_id': user.get('national_id'),
            'email': email
        }
        
        access_token = create_access_token(
            identity=str(user['_id']),
            additional_claims=additional_claims,
            expires_delta=timedelta(hours=24)
        )
        
        refresh_token = create_refresh_token(
            identity=str(user['_id']),
            expires_delta=timedelta(days=30)
        )
        
        current_app.logger.info(f"✅ User logged in: {email}")
        
        return jsonify({
            'success': True,
            'message': 'Login successful',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': {
                'id': str(user['_id']),
                'email': email,
                'full_name': user.get('full_name', f"{user.get('first_name')} {user.get('last_name')}"),
                'role': user.get('role', 'citizen'),
                'national_id': user.get('national_id')
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"❌ Login error: {e}")
        return jsonify({
            'success': False,
            'error': 'An error occurred during login'
        }), 500


@user_portal_bp.route('/dashboard', methods=['GET'])
def dashboard_page():
    """User dashboard page"""
    return render_template('user_dashboard.html')


@user_portal_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get current user's profile"""
    try:
        user_id = get_jwt_identity()
        user = mongo.db.users.find_one({'_id': ObjectId(user_id)})
        
        if not user:
            return jsonify({
                'success': False,
                'error': 'User not found'
            }), 404
        
        # Remove sensitive data
        user.pop('password_hash', None)
        user.pop('face_embedding', None)
        if user.get('algorand_account') and 'private_key' in user['algorand_account']:
            user['algorand_account'].pop('private_key')
        
        # Convert ObjectId to string
        user['_id'] = str(user['_id'])
        
        return jsonify({
            'success': True,
            'profile': user
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"❌ Error fetching profile: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500 
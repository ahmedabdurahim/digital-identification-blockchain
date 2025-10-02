"""
Admin Portal Routes for Ethiopian Digital Identity System
Handles admin authentication, user registration, and ID card generation.
"""
from flask import Blueprint, render_template, request, jsonify, send_file, current_app, session, redirect, url_for
from functools import wraps
from datetime import datetime
import bcrypt
from bson import ObjectId
from app.extensions import mongo
from app.services.algorand_service import get_algorand_service
from app.services.algorand_funding_service import AlgorandFundingService
from app.services.id_card_service import id_card_service
from app.services.face_recognition_service import face_recognition_service
import hashlib
import io
import random
import string

admin_bp = Blueprint('admin', __name__, url_prefix='/admin', template_folder='../templates/admin')

# Admin credentials (in production, use proper database with hashed passwords)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = bcrypt.hashpw("admin123".encode('utf-8'), bcrypt.gensalt())


def admin_required(f):
    """Decorator to require admin authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated_function


def generate_national_id():
    """Generate a unique Ethiopian National ID number"""
    # Format: ETH-YYYY-XXXXXXXX (ETH + Year + 8 random digits)
    year = datetime.now().year
    random_part = ''.join(random.choices(string.digits, k=8))
    return f"ETH-{year}-{random_part}"


@admin_bp.route('/login', methods=['GET'])
def login():
    """Admin login page"""
    if session.get('admin_logged_in'):
        return redirect(url_for('admin.dashboard'))
    return render_template('admin_login.html')


@admin_bp.route('/login', methods=['POST'])
def login_post():
    """Handle admin login"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if username == ADMIN_USERNAME and bcrypt.checkpw(password.encode('utf-8'), ADMIN_PASSWORD_HASH):
        session['admin_logged_in'] = True
        session['admin_username'] = username
        return jsonify({
            'success': True,
            'message': 'Login successful'
        }), 200
    
    return jsonify({
        'success': False,
        'message': 'Invalid credentials'
    }), 401


@admin_bp.route('/logout')
def logout():
    """Admin logout"""
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    return redirect(url_for('admin.login'))


@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    """Admin dashboard - shows user registration form"""
    # Get statistics
    total_users = mongo.db.users.count_documents({})
    recent_users = list(mongo.db.users.find().sort('created_at', -1).limit(10))
    
    return render_template('admin_dashboard.html', 
                          total_users=total_users,
                          recent_users=recent_users)


@admin_bp.route('/register-user', methods=['POST'])
@admin_required
def register_user():
    """
    Register a new citizen with complete digital identity information
    
    Expected JSON includes all identity fields:
    - Personal: first_name, middle_name, last_name, dob, gender
    - Physical: eye_color, hair_color, height, weight, blood_type
    - Location: place_of_birth, nationality, residential_address
    - Contact: phone, email, emergency_contact
    - Biometric: photo, fingerprint_data (optional)
    - Documents: password
    """
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['first_name', 'last_name', 'dob', 'gender', 'nationality', 'email', 'password', 'photo']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400
        
        # Check if email already exists
        if mongo.db.users.find_one({'email': data['email']}):
            return jsonify({
                'success': False,
                'error': 'Email already registered'
            }), 400
        
        # Check for duplicate face - TEMPORARILY DISABLED
        photo_base64 = data['photo']
        
        # TEMPORARY: Skip face detection and accept any photo
        current_app.logger.info("⚠️ Face detection TEMPORARILY DISABLED - accepting all photos")
        new_embedding = None
        
        # Generate National ID (Ethiopian format)
        national_id = generate_national_id()
        while mongo.db.users.find_one({'national_id': national_id}):
            national_id = generate_national_id()
        
        # Generate ID card number (different format for card display)
        id_card_number = generate_id_card_number()
        while mongo.db.users.find_one({'id_card_number': id_card_number}):
            id_card_number = generate_id_card_number()
        
        # Calculate dates
        issue_date = datetime.utcnow()
        expiry_date = issue_date.replace(year=issue_date.year + 10)  # 10-year validity
        
        # Hash password
        password_hash = bcrypt.hashpw(data['password'].encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Create Algorand account
        algorand_service = get_algorand_service()
        algorand_account = None
        blockchain_tx_id = None
        
        if algorand_service and algorand_service.initialized:
            try:
                user_account_data = {
                    'email': data['email'],
                    'national_id': national_id,
                    'full_name': f"{data['first_name']} {data.get('middle_name', '')} {data['last_name']}".strip()
                }
                algorand_account = algorand_service.create_user_account(user_account_data)
                
                # Fund the account automatically
                funding_service = AlgorandFundingService()
                funding_result = funding_service.fund_new_user_account(
                    algorand_account['address'],
                    {'email': data['email'], 'national_id': national_id}
                )
                
                if funding_result.get('funded'):
                    current_app.logger.info(f"✅ Account funded: {funding_result.get('tx_id', 'pending')}")
                    
                    # Store identity hash on blockchain
                    identity_data = {
                        'national_id': national_id,
                        'full_name': f"{data['first_name']} {data.get('middle_name', '')} {data['last_name']}".strip(),
                        'dob': data['dob'],
                        'nationality': data['nationality'],
                        'photo_hash': hashlib.sha256(photo_base64.encode()).hexdigest()
                    }
                    
                    blockchain_result = algorand_service.store_user_identity_on_blockchain(
                        identity_data,
                        algorand_account['private_key']
                    )
                    
                    if blockchain_result['success']:
                        blockchain_tx_id = blockchain_result['tx_id']
                        current_app.logger.info(f"✅ Identity stored on blockchain: {blockchain_tx_id}")
                    else:
                        current_app.logger.warning(f"⚠️ Failed to store identity on blockchain: {blockchain_result.get('error')}")
                else:
                    current_app.logger.warning(f"⚠️ Account funding failed: {funding_result.get('error')}")
                
            except Exception as e:
                current_app.logger.error(f"❌ Blockchain error: {e}")
        
        # Create comprehensive user document
        full_name = f"{data['first_name']} {data.get('middle_name', '')} {data['last_name']}".strip()
        
        user_doc = {
            # Basic Information
            'first_name': data['first_name'],
            'middle_name': data.get('middle_name', ''),
            'last_name': data['last_name'],
            'full_name': full_name,
            'dob': data['dob'],
            'gender': data['gender'],
            
            # Physical Characteristics
            'eye_color': data.get('eye_color', ''),
            'hair_color': data.get('hair_color', ''),
            'height': data.get('height', ''),  # in cm
            'weight': data.get('weight', ''),  # in kg
            'blood_type': data.get('blood_type', ''),
            
            # Location Information
            'place_of_birth': data.get('place_of_birth', ''),
            'nationality': data['nationality'],
            'residential_address': data.get('residential_address', ''),
            
            # Contact Information
            'phone': data.get('phone', ''),
            'email': data['email'],
            'emergency_contact': data.get('emergency_contact', ''),
            
            # Identity Documents
            'national_id': national_id,
            'id_card_number': id_card_number,
            'issue_date': issue_date,
            'expiry_date': expiry_date,
            
            # Authentication
            'password_hash': password_hash,
            
            # Biometric Data
            'photo': photo_base64,
            'face_embedding': new_embedding,
            'fingerprint_data': data.get('fingerprint_data', ''),  # Placeholder
            
            # Account Information
            'role': 'citizen',
            'status': 'active',
            'created_at': datetime.utcnow(),
            'created_by': session.get('admin_username', 'admin'),
            
            # Blockchain Information
            'algorand_account': algorand_account,
            'blockchain_tx_id': blockchain_tx_id
        }
        
        # Insert user into database
        result = mongo.db.users.insert_one(user_doc)
        user_id = str(result.inserted_id)
        
        current_app.logger.info(f"✅ User registered: {data['email']} (ID: {national_id})")
        
        return jsonify({
            'success': True,
            'message': 'Citizen registered successfully',
            'user': {
                'id': user_id,
                'national_id': national_id,
                'id_card_number': id_card_number,
                'full_name': full_name,
                'email': data['email'],
                'issue_date': issue_date.strftime('%Y-%m-%d'),
                'expiry_date': expiry_date.strftime('%Y-%m-%d'),
                'algorand_address': algorand_account['address'] if algorand_account else None,
                'blockchain_tx_id': blockchain_tx_id
            }
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"❌ Registration error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


def generate_id_card_number():
    """Generate a unique ID card number format: ETH-ID-XXXXXXXX"""
    random_part = ''.join(random.choices(string.digits, k=8))
    return f"ETH-ID-{random_part}"


@admin_bp.route('/generate-id-card/<user_id>', methods=['GET'])
@admin_required
def generate_id_card(user_id):
    """Generate and download ID card PDF for a user"""
    try:
        # Get user from database
        user = mongo.db.users.find_one({'_id': ObjectId(user_id)})
        
        if not user:
            return jsonify({
                'success': False,
                'error': 'User not found'
            }), 404
        
        # Prepare user data for ID card
        card_data = {
            'full_name': user.get('full_name', f"{user.get('first_name')} {user.get('last_name')}"),
            'national_id': user.get('national_id'),
            'dob': user.get('dob'),
            'nationality': user.get('nationality', 'Ethiopian'),
            'email': user.get('email'),
            'photo': user.get('photo'),
            'algorand_address': user.get('algorand_account', {}).get('address', 'N/A'),
            'issue_date': user.get('created_at', datetime.utcnow()).strftime('%Y-%m-%d')
        }
        
        # Generate PDF
        pdf_buffer = id_card_service.generate_id_card(card_data)
        
        # Send PDF file
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'ID_Card_{card_data["national_id"]}.pdf'
        )
        
    except Exception as e:
        current_app.logger.error(f"❌ ID card generation error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/id-card-preview/<user_id>', methods=['GET'])
@admin_required
def id_card_preview(user_id):
    """Preview ID card as HTML with front and back sides"""
    try:
        user = mongo.db.users.find_one({'_id': ObjectId(user_id)})
        
        if not user:
            return "User not found", 404
        
        # Prepare user data
        card_data = {
            'full_name': user.get('full_name', f"{user.get('first_name')} {user.get('last_name')}"),
            'national_id': user.get('national_id'),
            'id_card_number': user.get('id_card_number', user.get('national_id')),
            'dob': user.get('dob'),
            'gender': user.get('gender'),
            'nationality': user.get('nationality', 'Ethiopian'),
            'email': user.get('email'),
            'phone': user.get('phone'),
            'photo': user.get('photo'),
            'height': user.get('height'),
            'weight': user.get('weight'),
            'eye_color': user.get('eye_color'),
            'hair_color': user.get('hair_color'),
            'blood_type': user.get('blood_type'),
            'place_of_birth': user.get('place_of_birth'),
            'residential_address': user.get('residential_address'),
            'emergency_contact': user.get('emergency_contact'),
            'algorand_address': user.get('algorand_account', {}).get('address', 'N/A'),
            'blockchain_tx_id': user.get('blockchain_tx_id', 'Pending'),
            'issue_date': user.get('issue_date', datetime.utcnow()).strftime('%Y-%m-%d') if isinstance(user.get('issue_date'), datetime) else user.get('issue_date'),
            'expiry_date': user.get('expiry_date', datetime.utcnow()).strftime('%Y-%m-%d') if isinstance(user.get('expiry_date'), datetime) else user.get('expiry_date')
        }
        
        return render_template('admin/id_card_preview.html', user=card_data, user_id=user_id)
        
    except Exception as e:
        current_app.logger.error(f"❌ ID card preview error: {e}")
        return f"Error: {str(e)}", 500


@admin_bp.route('/users', methods=['GET'])
@admin_required
def list_users():
    """Get list of all users"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        
        total_users = mongo.db.users.count_documents({})
        users = list(mongo.db.users.find()
                    .sort('created_at', -1)
                    .skip((page - 1) * per_page)
                    .limit(per_page))
        
        # Convert ObjectId to string
        for user in users:
            user['_id'] = str(user['_id'])
            user.pop('password_hash', None)
            user.pop('face_embedding', None)
            user.pop('photo', None)  # Don't send photo in list
            
            if user.get('algorand_account') and 'private_key' in user['algorand_account']:
                user['algorand_account'].pop('private_key')
        
        return jsonify({
            'success': True,
            'users': users,
            'total': total_users,
            'page': page,
            'per_page': per_page,
            'total_pages': (total_users + per_page - 1) // per_page
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"❌ Error fetching users: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500 
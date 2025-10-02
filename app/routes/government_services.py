"""
Government Services Routes for Ethiopian Digital Identity System
Handles banks, penalties, taxes, and summons management via API endpoints.
"""
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from bson import ObjectId
from datetime import datetime
from app.extensions import mongo

gov_services_bp = Blueprint('gov_services', __name__, url_prefix='/api/gov-services')


# ==================== BANKS ====================

@gov_services_bp.route('/banks', methods=['POST'])
def create_bank():
    """
    Create or link a bank account to a user
    
    POST /api/gov-services/banks
    {
        "national_id": "ETH-2025-12345678",
        "bank_name": "Commercial Bank of Ethiopia",
        "account_number": "1234567890",
        "account_type": "Savings",
        "branch": "Addis Ababa Main Branch",
        "balance": 10000.00,
        "status": "active"
    }
    """
    try:
        data = request.get_json()
        
        required_fields = ['national_id', 'bank_name', 'account_number']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Verify user exists
        user = mongo.db.users.find_one({'national_id': data['national_id']})
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        bank_doc = {
            'national_id': data['national_id'],
            'user_id': str(user['_id']),
            'bank_name': data['bank_name'],
            'account_number': data['account_number'],
            'account_type': data.get('account_type', 'Savings'),
            'branch': data.get('branch', ''),
            'balance': data.get('balance', 0.0),
            'status': data.get('status', 'active'),
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        
        result = mongo.db.banks.insert_one(bank_doc)
        
        return jsonify({
            'success': True,
            'message': 'Bank account created successfully',
            'bank_id': str(result.inserted_id)
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Error creating bank: {e}")
        return jsonify({'error': str(e)}), 500


@gov_services_bp.route('/banks/<national_id>', methods=['GET'])
@jwt_required()
def get_user_banks(national_id):
    """Get all bank accounts for a user"""
    try:
        banks = list(mongo.db.banks.find({'national_id': national_id}))
        
        for bank in banks:
            bank['_id'] = str(bank['_id'])
        
        return jsonify({
            'success': True,
            'banks': banks
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== PENALTIES/FINES ====================

@gov_services_bp.route('/penalties', methods=['POST'])
def create_penalty():
    """
    Create a penalty/fine for a user
    
    POST /api/gov-services/penalties
    {
        "national_id": "ETH-2025-12345678",
        "type": "Traffic Violation",
        "description": "Speeding - 20 km/h over limit",
        "amount": 500.00,
        "issued_by": "Traffic Police",
        "issued_date": "2025-10-02",
        "due_date": "2025-11-02",
        "location": "Addis Ababa"
    }
    """
    try:
        data = request.get_json()
        
        required_fields = ['national_id', 'type', 'description', 'amount']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Verify user exists
        user = mongo.db.users.find_one({'national_id': data['national_id']})
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        penalty_doc = {
            'national_id': data['national_id'],
            'user_id': str(user['_id']),
            'type': data['type'],
            'description': data['description'],
            'amount': float(data['amount']),
            'issued_by': data.get('issued_by', 'Government Authority'),
            'issued_date': data.get('issued_date', datetime.utcnow().strftime('%Y-%m-%d')),
            'due_date': data.get('due_date'),
            'location': data.get('location', ''),
            'status': 'pending',
            'paid_amount': 0.0,
            'payment_date': None,
            'created_at': datetime.utcnow()
        }
        
        result = mongo.db.penalties.insert_one(penalty_doc)
        
        return jsonify({
            'success': True,
            'message': 'Penalty created successfully',
            'penalty_id': str(result.inserted_id)
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Error creating penalty: {e}")
        return jsonify({'error': str(e)}), 500


@gov_services_bp.route('/penalties/<national_id>', methods=['GET'])
@jwt_required()
def get_user_penalties(national_id):
    """Get all penalties for a user"""
    try:
        penalties = list(mongo.db.penalties.find({'national_id': national_id}))
        
        for penalty in penalties:
            penalty['_id'] = str(penalty['_id'])
        
        return jsonify({
            'success': True,
            'penalties': penalties
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gov_services_bp.route('/penalties/<penalty_id>/settle', methods=['POST'])
@jwt_required()
def settle_penalty(penalty_id):
    """
    Settle/pay a penalty
    
    POST /api/gov-services/penalties/<penalty_id>/settle
    {
        "amount": 500.00,
        "payment_method": "Bank Transfer",
        "reference_number": "REF123456"
    }
    """
    try:
        data = request.get_json()
        
        penalty = mongo.db.penalties.find_one({'_id': ObjectId(penalty_id)})
        if not penalty:
            return jsonify({'error': 'Penalty not found'}), 404
        
        amount_paid = float(data.get('amount', 0))
        new_paid_amount = penalty.get('paid_amount', 0) + amount_paid
        
        status = 'paid' if new_paid_amount >= penalty['amount'] else 'partial'
        
        mongo.db.penalties.update_one(
            {'_id': ObjectId(penalty_id)},
            {'$set': {
                'paid_amount': new_paid_amount,
                'status': status,
                'payment_date': datetime.utcnow().strftime('%Y-%m-%d'),
                'payment_method': data.get('payment_method', 'Cash'),
                'payment_reference': data.get('reference_number', ''),
                'updated_at': datetime.utcnow()
            }}
        )
        
        return jsonify({
            'success': True,
            'message': f'Payment of {amount_paid} ETB processed successfully',
            'status': status,
            'remaining': max(0, penalty['amount'] - new_paid_amount)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== TAXES ====================

@gov_services_bp.route('/taxes', methods=['POST'])
def create_tax():
    """
    Create a tax assessment for a user
    
    POST /api/gov-services/taxes
    {
        "national_id": "ETH-2025-12345678",
        "tax_type": "Income Tax",
        "tax_year": "2025",
        "description": "Annual Income Tax Assessment",
        "amount": 15000.00,
        "due_date": "2025-12-31",
        "assessment_date": "2025-01-15"
    }
    """
    try:
        data = request.get_json()
        
        required_fields = ['national_id', 'tax_type', 'amount']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Verify user exists
        user = mongo.db.users.find_one({'national_id': data['national_id']})
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        tax_doc = {
            'national_id': data['national_id'],
            'user_id': str(user['_id']),
            'tax_type': data['tax_type'],
            'tax_year': data.get('tax_year', str(datetime.now().year)),
            'description': data.get('description', ''),
            'amount': float(data['amount']),
            'due_date': data.get('due_date'),
            'assessment_date': data.get('assessment_date', datetime.utcnow().strftime('%Y-%m-%d')),
            'status': 'pending',
            'paid_amount': 0.0,
            'payment_date': None,
            'created_at': datetime.utcnow()
        }
        
        result = mongo.db.taxes.insert_one(tax_doc)
        
        return jsonify({
            'success': True,
            'message': 'Tax assessment created successfully',
            'tax_id': str(result.inserted_id)
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Error creating tax: {e}")
        return jsonify({'error': str(e)}), 500


@gov_services_bp.route('/taxes/<national_id>', methods=['GET'])
@jwt_required()
def get_user_taxes(national_id):
    """Get all tax assessments for a user"""
    try:
        taxes = list(mongo.db.taxes.find({'national_id': national_id}))
        
        for tax in taxes:
            tax['_id'] = str(tax['_id'])
        
        return jsonify({
            'success': True,
            'taxes': taxes
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gov_services_bp.route('/taxes/<tax_id>/settle', methods=['POST'])
@jwt_required()
def settle_tax(tax_id):
    """
    Pay/settle a tax
    
    POST /api/gov-services/taxes/<tax_id>/settle
    {
        "amount": 15000.00,
        "payment_method": "Bank Transfer",
        "reference_number": "TAX-REF-123456"
    }
    """
    try:
        data = request.get_json()
        
        tax = mongo.db.taxes.find_one({'_id': ObjectId(tax_id)})
        if not tax:
            return jsonify({'error': 'Tax not found'}), 404
        
        amount_paid = float(data.get('amount', 0))
        new_paid_amount = tax.get('paid_amount', 0) + amount_paid
        
        status = 'paid' if new_paid_amount >= tax['amount'] else 'partial'
        
        mongo.db.taxes.update_one(
            {'_id': ObjectId(tax_id)},
            {'$set': {
                'paid_amount': new_paid_amount,
                'status': status,
                'payment_date': datetime.utcnow().strftime('%Y-%m-%d'),
                'payment_method': data.get('payment_method', 'Cash'),
                'payment_reference': data.get('reference_number', ''),
                'updated_at': datetime.utcnow()
            }}
        )
        
        return jsonify({
            'success': True,
            'message': f'Payment of {amount_paid} ETB processed successfully',
            'status': status,
            'remaining': max(0, tax['amount'] - new_paid_amount)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== SUMMONS ====================

@gov_services_bp.route('/summons', methods=['POST'])
def create_summons():
    """
    Create a court summons for a user
    
    POST /api/gov-services/summons
    {
        "national_id": "ETH-2025-12345678",
        "case_number": "CASE-2025-001",
        "court_name": "Addis Ababa High Court",
        "hearing_date": "2025-11-15",
        "hearing_time": "10:00 AM",
        "case_type": "Civil",
        "description": "Property Dispute",
        "location": "Court Room 3, Main Building",
        "issued_by": "Court Clerk"
    }
    """
    try:
        data = request.get_json()
        
        required_fields = ['national_id', 'case_number', 'court_name', 'hearing_date']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Verify user exists
        user = mongo.db.users.find_one({'national_id': data['national_id']})
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        summons_doc = {
            'national_id': data['national_id'],
            'user_id': str(user['_id']),
            'case_number': data['case_number'],
            'court_name': data['court_name'],
            'hearing_date': data['hearing_date'],
            'hearing_time': data.get('hearing_time', ''),
            'case_type': data.get('case_type', 'General'),
            'description': data.get('description', ''),
            'location': data.get('location', ''),
            'issued_by': data.get('issued_by', 'Court Authority'),
            'status': 'pending',
            'acknowledged': False,
            'created_at': datetime.utcnow()
        }
        
        result = mongo.db.summons.insert_one(summons_doc)
        
        return jsonify({
            'success': True,
            'message': 'Summons created successfully',
            'summons_id': str(result.inserted_id)
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Error creating summons: {e}")
        return jsonify({'error': str(e)}), 500


@gov_services_bp.route('/summons/<national_id>', methods=['GET'])
@jwt_required()
def get_user_summons(national_id):
    """Get all summons for a user"""
    try:
        summons = list(mongo.db.summons.find({'national_id': national_id}))
        
        for s in summons:
            s['_id'] = str(s['_id'])
        
        return jsonify({
            'success': True,
            'summons': summons
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gov_services_bp.route('/summons/<summons_id>/acknowledge', methods=['POST'])
@jwt_required()
def acknowledge_summons(summons_id):
    """
    Acknowledge receipt of summons
    
    POST /api/gov-services/summons/<summons_id>/acknowledge
    """
    try:
        summons = mongo.db.summons.find_one({'_id': ObjectId(summons_id)})
        if not summons:
            return jsonify({'error': 'Summons not found'}), 404
        
        mongo.db.summons.update_one(
            {'_id': ObjectId(summons_id)},
            {'$set': {
                'acknowledged': True,
                'acknowledged_date': datetime.utcnow().strftime('%Y-%m-%d'),
                'updated_at': datetime.utcnow()
            }}
        )
        
        return jsonify({
            'success': True,
            'message': 'Summons acknowledged successfully'
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500 
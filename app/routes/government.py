"""
Government Services Blueprint: Administrative functions for citizen management.

This blueprint handles government administrative functions including:
- Bill management and payment processing
- Tax collection and payment processing  
- Court summons management
- Traffic and legal penalty management
- Credential issuance and management
"""
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from bson.objectid import ObjectId
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from app.models.user import UserService
from app.utils.decorators import require_government, require_citizen_or_self, get_current_user_info
from app.extensions import mongo
from app.utils import to_json_serializable, safe_jsonify
from app.models.audit import audit_service, AuditAction

government_bp = Blueprint('government', __name__, url_prefix='/government')


# ==================== BILLS MANAGEMENT ====================

@government_bp.route('/bill', methods=['POST'])
@require_government
def create_bill():
    """
    Create a new bill for a citizen.
    
    Government/admin can create bills for citizens.
    
    Request body:
    {
        "citizen_id": "user_id",
        "bill_type": "electricity|water|phone|internet|municipal",
        "amount": 1500.00,
        "currency": "ETB",
        "description": "Electricity bill for March 2024",
        "due_date": "2024-04-15",
        "issuer_name": "Ethiopian Electric Power Corporation"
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
        required_fields = ['citizen_id', 'bill_type', 'amount', 'due_date']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'status': 'error',
                    'message': f'Field {field} is required'
                }), 400
        
        # Validate citizen exists
        user_service = UserService()
        citizen = user_service.get_user_by_id(data['citizen_id'])
        if not citizen:
            return jsonify({
                'status': 'error',
                'message': 'Citizen not found'
            }), 404
        
        # Create bill document
        bill_doc = {
            'citizen_id': ObjectId(data['citizen_id']),
            'bill_type': data['bill_type'],
            'amount': float(data['amount']),
            'currency': data.get('currency', 'ETB'),
            'description': data.get('description', ''),
            'due_date': datetime.fromisoformat(data['due_date']),
            'issue_date': datetime.utcnow(),
            'status': 'unpaid',
            'issuer_name': data.get('issuer_name', 'Government Authority'),
            'issuer_id': get_jwt_identity(),
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        
        # Insert into MongoDB
        result = mongo.db.bills.insert_one(bill_doc)
        
        # Log audit
        audit_service.log_action(
            action=AuditAction.BILL_CREATE.value,
            success=True,
            user_id=get_jwt_identity(),
            additional_data={
                'bill_id': str(result.inserted_id),
                'citizen_id': data['citizen_id'],
                'amount': data['amount'],
                'bill_type': data['bill_type']
            }
        )
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'message': 'Bill created successfully',
            'bill_id': str(result.inserted_id),
            'bill': {
                **bill_doc,
                '_id': str(result.inserted_id),
                'citizen_id': data['citizen_id']
            }
        })), 201
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': f'Invalid data: {str(e)}'
        }), 400
    except Exception as e:
        current_app.logger.error(f"Bill creation error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to create bill'
        }), 500


@government_bp.route('/bill/<bill_id>/pay', methods=['POST'])
@jwt_required()
def pay_bill(bill_id):
    """
    Mark a bill as paid.
    
    Both government and citizens can mark bills as paid.
    Citizens can only pay their own bills.
    """
    try:
        current_user_id = get_jwt_identity()
        current_user_claims = get_jwt()
        user_role = current_user_claims.get('role')
        
        # Find the bill
        bill = mongo.db.bills.find_one({'_id': ObjectId(bill_id)})
        if not bill:
            return jsonify({
                'status': 'error',
                'message': 'Bill not found'
            }), 404
        
        # Check permissions
        if user_role == 'citizen' and str(bill['citizen_id']) != current_user_id:
            return jsonify({
                'status': 'error',
                'message': 'You can only pay your own bills'
            }), 403
        
        # Check if already paid
        if bill['status'] == 'paid':
            return jsonify({
                'status': 'error',
                'message': 'Bill is already paid'
            }), 400
        
        # Update bill status
        result = mongo.db.bills.update_one(
            {'_id': ObjectId(bill_id)},
            {
                '$set': {
                    'status': 'paid',
                    'paid_date': datetime.utcnow(),
                    'paid_by': current_user_id,
                    'updated_at': datetime.utcnow()
                }
            }
        )
        
        if result.modified_count == 0:
            return jsonify({
                'status': 'error',
                'message': 'Failed to update bill'
            }), 500
        
        # Log audit
        audit_service.log_action(
            action=AuditAction.BILL_VIEW.value,
            success=True,
            user_id=current_user_id,
            additional_data={
                'bill_id': bill_id,
                'action': 'payment',
                'amount': bill['amount']
            }
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Bill payment recorded successfully'
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Bill payment error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to process payment'
        }), 500


@government_bp.route('/bills', methods=['GET'])
@jwt_required()
def get_bills():
    """
    Get bills for current user.
    
    Citizens see only their own bills.
    Government sees all bills.
    """
    try:
        current_user_id = get_jwt_identity()
        current_user_claims = get_jwt()
        user_role = current_user_claims.get('role')
        
        # Build query based on role
        if user_role == 'government':
            # Government can see all bills
            query = {}
        else:
            # Citizens see only their own bills
            query = {'citizen_id': ObjectId(current_user_id)}
        
        # Get bills
        bills = list(mongo.db.bills.find(query).sort('created_at', -1))
        
        # Convert to JSON serializable format
        for bill in bills:
            bill['_id'] = str(bill['_id'])
            bill['citizen_id'] = str(bill['citizen_id'])
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'bills': bills,
            'count': len(bills)
        })), 200
        
    except Exception as e:
        current_app.logger.error(f"Get bills error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to retrieve bills'
        }), 500


# ==================== TAXES MANAGEMENT ====================

@government_bp.route('/tax', methods=['POST'])
@require_government
def create_tax():
    """
    Create a new tax obligation for a citizen.
    
    Request body:
    {
        "citizen_id": "user_id",
        "tax_type": "income|property|business|vehicle",
        "amount": 5000.00,
        "currency": "ETB",
        "description": "Annual income tax for 2024",
        "due_date": "2024-06-30",
        "tax_year": "2024"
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
        required_fields = ['citizen_id', 'tax_type', 'amount', 'due_date']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'status': 'error',
                    'message': f'Field {field} is required'
                }), 400
        
        # Validate citizen exists
        user_service = UserService()
        citizen = user_service.get_user_by_id(data['citizen_id'])
        if not citizen:
            return jsonify({
                'status': 'error',
                'message': 'Citizen not found'
            }), 404
        
        # Create tax document
        tax_doc = {
            'citizen_id': ObjectId(data['citizen_id']),
            'tax_type': data['tax_type'],
            'amount': float(data['amount']),
            'currency': data.get('currency', 'ETB'),
            'description': data.get('description', ''),
            'due_date': datetime.fromisoformat(data['due_date']),
            'tax_year': data.get('tax_year', str(datetime.now().year)),
            'issue_date': datetime.utcnow(),
            'status': 'unpaid',
            'issuer_name': 'Ethiopian Revenue and Customs Authority',
            'issuer_id': get_jwt_identity(),
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        
        # Insert into MongoDB
        result = mongo.db.taxes.insert_one(tax_doc)
        
        # Log audit
        audit_service.log_action(
            action=AuditAction.TAX_CREATE.value,
            success=True,
            user_id=get_jwt_identity(),
            additional_data={
                'tax_id': str(result.inserted_id),
                'citizen_id': data['citizen_id'],
                'amount': data['amount'],
                'tax_type': data['tax_type']
            }
        )
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'message': 'Tax created successfully',
            'tax_id': str(result.inserted_id),
            'tax': {
                **tax_doc,
                '_id': str(result.inserted_id),
                'citizen_id': data['citizen_id']
            }
        })), 201
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': f'Invalid data: {str(e)}'
        }), 400
    except Exception as e:
        current_app.logger.error(f"Tax creation error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to create tax'
        }), 500


@government_bp.route('/tax/<tax_id>/pay', methods=['POST'])
@jwt_required()
def pay_tax(tax_id):
    """Mark a tax as paid."""
    try:
        current_user_id = get_jwt_identity()
        current_user_claims = get_jwt()
        user_role = current_user_claims.get('role')
        
        # Find the tax
        tax = mongo.db.taxes.find_one({'_id': ObjectId(tax_id)})
        if not tax:
            return jsonify({
                'status': 'error',
                'message': 'Tax not found'
            }), 404
        
        # Check permissions
        if user_role == 'citizen' and str(tax['citizen_id']) != current_user_id:
            return jsonify({
                'status': 'error',
                'message': 'You can only pay your own taxes'
            }), 403
        
        # Check if already paid
        if tax['status'] == 'paid':
            return jsonify({
                'status': 'error',
                'message': 'Tax is already paid'
            }), 400
        
        # Update tax status
        result = mongo.db.taxes.update_one(
            {'_id': ObjectId(tax_id)},
            {
                '$set': {
                    'status': 'paid',
                    'paid_date': datetime.utcnow(),
                    'paid_by': current_user_id,
                    'updated_at': datetime.utcnow()
                }
            }
        )
        
        if result.modified_count == 0:
            return jsonify({
                'status': 'error',
                'message': 'Failed to update tax'
            }), 500
        
        # Log audit
        audit_service.log_action(
            action=AuditAction.TAX_VIEW.value,
            success=True,
            user_id=current_user_id,
            additional_data={
                'tax_id': tax_id,
                'action': 'payment',
                'amount': tax['amount']
            }
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Tax payment recorded successfully'
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Tax payment error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to process payment'
        }), 500


@government_bp.route('/taxes', methods=['GET'])
@jwt_required()
def get_taxes():
    """Get taxes for current user."""
    try:
        current_user_id = get_jwt_identity()
        current_user_claims = get_jwt()
        user_role = current_user_claims.get('role')
        
        # Build query based on role
        if user_role == 'government':
            query = {}
        else:
            query = {'citizen_id': ObjectId(current_user_id)}
        
        # Get taxes
        taxes = list(mongo.db.taxes.find(query).sort('created_at', -1))
        
        # Convert to JSON serializable format
        for tax in taxes:
            tax['_id'] = str(tax['_id'])
            tax['citizen_id'] = str(tax['citizen_id'])
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'taxes': taxes,
            'count': len(taxes)
        })), 200
        
    except Exception as e:
        current_app.logger.error(f"Get taxes error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to retrieve taxes'
        }), 500


# ==================== SUMMONS MANAGEMENT ====================

@government_bp.route('/summons', methods=['POST'])
@require_government
def create_summons():
    """
    Create a court summons for a citizen.
    
    Request body:
    {
        "citizen_id": "user_id",
        "summons_type": "civil|criminal|traffic|administrative",
        "description": "Court appearance required for traffic violation",
        "court_date": "2024-05-15T10:00:00",
        "location": "Federal High Court, Addis Ababa",
        "case_number": "CV-2024-001234"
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
        required_fields = ['citizen_id', 'summons_type', 'description', 'court_date']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'status': 'error',
                    'message': f'Field {field} is required'
                }), 400
        
        # Validate citizen exists
        user_service = UserService()
        citizen = user_service.get_user_by_id(data['citizen_id'])
        if not citizen:
            return jsonify({
                'status': 'error',
                'message': 'Citizen not found'
            }), 404
        
        # Create summons document
        summons_doc = {
            'citizen_id': ObjectId(data['citizen_id']),
            'summons_type': data['summons_type'],
            'description': data['description'],
            'court_date': datetime.fromisoformat(data['court_date']),
            'location': data.get('location', 'To be determined'),
            'case_number': data.get('case_number', ''),
            'issue_date': datetime.utcnow(),
            'status': 'pending',
            'issuer_name': 'Ethiopian Court System',
            'issuer_id': get_jwt_identity(),
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        
        # Insert into MongoDB
        result = mongo.db.summons.insert_one(summons_doc)
        
        # Log audit
        audit_service.log_action(
            action=AuditAction.SUMMONS_CREATE.value,
            success=True,
            user_id=get_jwt_identity(),
            additional_data={
                'summons_id': str(result.inserted_id),
                'citizen_id': data['citizen_id'],
                'summons_type': data['summons_type'],
                'court_date': data['court_date']
            }
        )
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'message': 'Summons created successfully',
            'summons_id': str(result.inserted_id),
            'summons': {
                **summons_doc,
                '_id': str(result.inserted_id),
                'citizen_id': data['citizen_id']
            }
        })), 201
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': f'Invalid data: {str(e)}'
        }), 400
    except Exception as e:
        current_app.logger.error(f"Summons creation error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to create summons'
        }), 500


@government_bp.route('/summons', methods=['GET'])
@jwt_required()
def get_summons():
    """Get summons for current user."""
    try:
        current_user_id = get_jwt_identity()
        current_user_claims = get_jwt()
        user_role = current_user_claims.get('role')
        
        # Build query based on role
        if user_role == 'government':
            query = {}
        else:
            query = {'citizen_id': ObjectId(current_user_id)}
        
        # Get summons
        summons = list(mongo.db.summons.find(query).sort('created_at', -1))
        
        # Convert to JSON serializable format
        for summon in summons:
            summon['_id'] = str(summon['_id'])
            summon['citizen_id'] = str(summon['citizen_id'])
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'summons': summons,
            'count': len(summons)
        })), 200
        
    except Exception as e:
        current_app.logger.error(f"Get summons error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to retrieve summons'
        }), 500


# ==================== PENALTIES MANAGEMENT ====================

@government_bp.route('/penalty', methods=['POST'])
@require_government
def create_penalty():
    """
    Create a penalty for a citizen.
    
    Request body:
    {
        "citizen_id": "user_id",
        "penalty_type": "traffic|parking|administrative|environmental",
        "amount": 500.00,
        "currency": "ETB",
        "description": "Speeding violation on Ring Road",
        "due_date": "2024-04-30",
        "violation_date": "2024-04-01",
        "location": "Ring Road, Addis Ababa"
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
        required_fields = ['citizen_id', 'penalty_type', 'amount', 'description', 'due_date']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'status': 'error',
                    'message': f'Field {field} is required'
                }), 400
        
        # Validate citizen exists
        user_service = UserService()
        citizen = user_service.get_user_by_id(data['citizen_id'])
        if not citizen:
            return jsonify({
                'status': 'error',
                'message': 'Citizen not found'
            }), 404
        
        # Create penalty document
        penalty_doc = {
            'citizen_id': ObjectId(data['citizen_id']),
            'penalty_type': data['penalty_type'],
            'amount': float(data['amount']),
            'currency': data.get('currency', 'ETB'),
            'description': data['description'],
            'due_date': datetime.fromisoformat(data['due_date']),
            'violation_date': datetime.fromisoformat(data['violation_date']) if data.get('violation_date') else datetime.utcnow(),
            'location': data.get('location', ''),
            'issue_date': datetime.utcnow(),
            'status': 'unpaid',
            'issuer_name': 'Ethiopian Traffic Police',
            'issuer_id': get_jwt_identity(),
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        
        # Insert into MongoDB
        result = mongo.db.penalties.insert_one(penalty_doc)
        
        # Log audit
        audit_service.log_action(
            action=AuditAction.PENALTY_CREATE.value,
            success=True,
            user_id=get_jwt_identity(),
            additional_data={
                'penalty_id': str(result.inserted_id),
                'citizen_id': data['citizen_id'],
                'amount': data['amount'],
                'penalty_type': data['penalty_type']
            }
        )
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'message': 'Penalty created successfully',
            'penalty_id': str(result.inserted_id),
            'penalty': {
                **penalty_doc,
                '_id': str(result.inserted_id),
                'citizen_id': data['citizen_id']
            }
        })), 201
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': f'Invalid data: {str(e)}'
        }), 400
    except Exception as e:
        current_app.logger.error(f"Penalty creation error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to create penalty'
        }), 500


@government_bp.route('/penalty/<penalty_id>/pay', methods=['POST'])
@jwt_required()
def pay_penalty(penalty_id):
    """Mark a penalty as paid."""
    try:
        current_user_id = get_jwt_identity()
        current_user_claims = get_jwt()
        user_role = current_user_claims.get('role')
        
        # Find the penalty
        penalty = mongo.db.penalties.find_one({'_id': ObjectId(penalty_id)})
        if not penalty:
            return jsonify({
                'status': 'error',
                'message': 'Penalty not found'
            }), 404
        
        # Check permissions
        if user_role == 'citizen' and str(penalty['citizen_id']) != current_user_id:
            return jsonify({
                'status': 'error',
                'message': 'You can only pay your own penalties'
            }), 403
        
        # Check if already paid
        if penalty['status'] == 'paid':
            return jsonify({
                'status': 'error',
                'message': 'Penalty is already paid'
            }), 400
        
        # Update penalty status
        result = mongo.db.penalties.update_one(
            {'_id': ObjectId(penalty_id)},
            {
                '$set': {
                    'status': 'paid',
                    'paid_date': datetime.utcnow(),
                    'paid_by': current_user_id,
                    'updated_at': datetime.utcnow()
                }
            }
        )
        
        if result.modified_count == 0:
            return jsonify({
                'status': 'error',
                'message': 'Failed to update penalty'
            }), 500
        
        # Log audit
        audit_service.log_action(
            action=AuditAction.PENALTY_VIEW.value,
            success=True,
            user_id=current_user_id,
            additional_data={
                'penalty_id': penalty_id,
                'action': 'payment',
                'amount': penalty['amount']
            }
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Penalty payment recorded successfully'
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Penalty payment error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to process payment'
        }), 500


@government_bp.route('/penalties', methods=['GET'])
@jwt_required()
def get_penalties():
    """Get penalties for current user."""
    try:
        current_user_id = get_jwt_identity()
        current_user_claims = get_jwt()
        user_role = current_user_claims.get('role')
        
        # Build query based on role
        if user_role == 'government':
            query = {}
        else:
            query = {'citizen_id': ObjectId(current_user_id)}
        
        # Get penalties
        penalties = list(mongo.db.penalties.find(query).sort('created_at', -1))
        
        # Convert to JSON serializable format
        for penalty in penalties:
            penalty['_id'] = str(penalty['_id'])
            penalty['citizen_id'] = str(penalty['citizen_id'])
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'penalties': penalties,
            'count': len(penalties)
        })), 200
        
    except Exception as e:
        current_app.logger.error(f"Get penalties error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to retrieve penalties'
        }), 500


# ==================== STATISTICS AND REPORTS ====================

@government_bp.route('/stats', methods=['GET'])
@require_government
def get_government_stats():
    """Get government statistics for admin dashboard."""
    try:
        stats = {}
        
        # Count documents in each collection
        stats['total_bills'] = mongo.db.bills.count_documents({})
        stats['unpaid_bills'] = mongo.db.bills.count_documents({'status': 'unpaid'})
        stats['total_taxes'] = mongo.db.taxes.count_documents({})
        stats['unpaid_taxes'] = mongo.db.taxes.count_documents({'status': 'unpaid'})
        stats['total_summons'] = mongo.db.summons.count_documents({})
        stats['pending_summons'] = mongo.db.summons.count_documents({'status': 'pending'})
        stats['total_penalties'] = mongo.db.penalties.count_documents({})
        stats['unpaid_penalties'] = mongo.db.penalties.count_documents({'status': 'unpaid'})
        
        # Revenue statistics
        bill_revenue = list(mongo.db.bills.aggregate([
            {'$match': {'status': 'paid'}},
            {'$group': {'_id': None, 'total': {'$sum': '$amount'}}}
        ]))
        stats['bill_revenue'] = bill_revenue[0]['total'] if bill_revenue else 0
        
        tax_revenue = list(mongo.db.taxes.aggregate([
            {'$match': {'status': 'paid'}},
            {'$group': {'_id': None, 'total': {'$sum': '$amount'}}}
        ]))
        stats['tax_revenue'] = tax_revenue[0]['total'] if tax_revenue else 0
        
        penalty_revenue = list(mongo.db.penalties.aggregate([
            {'$match': {'status': 'paid'}},
            {'$group': {'_id': None, 'total': {'$sum': '$amount'}}}
        ]))
        stats['penalty_revenue'] = penalty_revenue[0]['total'] if penalty_revenue else 0
        
        stats['total_revenue'] = stats['bill_revenue'] + stats['tax_revenue'] + stats['penalty_revenue']
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'statistics': stats
        })), 200
        
    except Exception as e:
        current_app.logger.error(f"Government stats error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to retrieve statistics'
        }), 500


# Error handlers
@government_bp.errorhandler(403)
def handle_forbidden(e):
    """Handle forbidden access."""
    return jsonify({
        'status': 'error',
        'message': 'Access denied: Government privileges required'
    }), 403


@government_bp.errorhandler(404)
def handle_not_found(e):
    """Handle not found errors."""
    return jsonify({
        'status': 'error',
        'message': 'Resource not found'
    }), 404 

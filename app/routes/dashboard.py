"""
Dashboard Blueprint: Citizen dashboard and profile management.

This blueprint provides dashboard functionality for citizens to view:
- Personal profile information
- Government interactions (bills, summons, penalties, taxes)
- Issued credentials and their status
- Photo upload and profile management
"""
from flask import Blueprint, jsonify, request, render_template, current_app, redirect, url_for
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from bson.objectid import ObjectId
from datetime import datetime
from typing import Dict, Any, List

from app.models.user import UserService
from app.models.credential import CredentialService
from app.extensions import mongo
from app.utils import to_json_serializable, safe_jsonify
from app.models.audit import audit_service, AuditAction

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')


@dashboard_bp.route('/page', methods=['GET'])
def dashboard_page():
    """
    Serve the dashboard HTML page.
    
    This endpoint serves the static HTML dashboard that will make AJAX calls
    to the API endpoints for data.
    """
    return render_template('dashboard.html')


@dashboard_bp.route('/login-page', methods=['GET'])
def login_page():
    """
    Serve a simple login page for accessing the dashboard.
    """
    return render_template('login.html')


@dashboard_bp.route('/', methods=['GET'])
@jwt_required()
def dashboard_overview():
    """
    Dashboard overview showing citizen profile and government interactions.
    
    Returns citizen's:
    - Personal profile information
    - Summary counts of bills, summons, penalties, taxes
    - Recent activities and notifications
    - Profile completion status
    """
    try:
        current_user_id = get_jwt_identity()
        current_user_claims = get_jwt()
        
        # Verify user role
        if current_user_claims.get('role') != 'citizen':
            return jsonify({
                'status': 'error',
                'message': 'Dashboard access restricted to citizens'
            }), 403
        
        # Get user service
        user_service = UserService()
        user_info = user_service.get_user_by_id(current_user_id)
        
        if not user_info:
            return jsonify({
                'status': 'error',
                'message': 'User not found'
            }), 404
        
        # Get government interactions summary
        government_summary = _get_government_interactions_summary(current_user_id)
        
        # Get credentials summary
        credential_service = CredentialService()
        credentials_summary = credential_service.get_user_credentials_summary(current_user_id)
        
        # Calculate profile completion
        profile_completion = _calculate_profile_completion(user_info)
        
        # Recent activities (last 10)
        recent_activities = _get_recent_activities(current_user_id, limit=10)
        
        # Log dashboard access
        audit_service.log_action(
            action=AuditAction.PROFILE_VIEW.value,
            success=True,
            user_id=current_user_id,
            endpoint=request.endpoint,
            additional_data={
                'dashboard_type': 'overview',
                'profile_completion': profile_completion['percentage']
            }
        )
        
        dashboard_data = {
            'status': 'success',
            'user': {
                'user_id': current_user_id,
                'email': user_info.get('email'),
                'profile': user_info.get('profile', {}),
                'did_id': user_info.get('did_id'),
                'is_verified': user_info.get('is_verified', False),
                'verification_level': user_info.get('verification_level', 'basic'),
                'created_at': user_info.get('created_at'),
                'has_face_hash': bool(user_info.get('profile', {}).get('face_hash'))
            },
            'government_interactions': government_summary,
            'credentials': credentials_summary,
            'profile_completion': profile_completion,
            'recent_activities': recent_activities,
            'dashboard_stats': {
                'total_interactions': sum(government_summary.values()),
                'active_credentials': credentials_summary.get('active_count', 0),
                'last_login': user_info.get('last_login'),
                'account_age_days': _calculate_account_age_days(user_info.get('created_at'))
            }
        }
        
        return jsonify(safe_jsonify(dashboard_data)), 200
        
    except Exception as e:
        current_app.logger.error(f"Dashboard overview error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to load dashboard'
        }), 500


@dashboard_bp.route('/credentials', methods=['GET'])
@jwt_required()
def dashboard_credentials():
    """
    List all credentials issued to the logged-in citizen.
    
    Returns detailed information about each credential:
    - Credential type and details
    - Issue date and issuer information
    - Current status (active, revoked, expired)
    - Verification history
    """
    try:
        current_user_id = get_jwt_identity()
        current_user_claims = get_jwt()
        
        # Verify user role
        if current_user_claims.get('role') != 'citizen':
            return jsonify({
                'status': 'error',
                'message': 'Credentials access restricted to citizens'
            }), 403
        
        # Get credentials
        credential_service = CredentialService()
        credentials = credential_service.get_user_credentials(current_user_id)
        
        # Process credentials for display
        processed_credentials = []
        for cred in credentials:
            processed_cred = {
                'credential_id': str(cred.get('_id')),
                'type': cred.get('credential_type'),
                'title': cred.get('credential_data', {}).get('title', 'Unknown Credential'),
                'issuer': cred.get('issuer_name', 'Government Authority'),
                'issue_date': cred.get('issue_date'),
                'expiry_date': cred.get('expiry_date'),
                'status': cred.get('status', 'active'),
                'is_revoked': cred.get('is_revoked', False),
                'verification_count': len(cred.get('verification_history', [])),
                'last_verified': _get_last_verification_date(cred.get('verification_history', [])),
                'credential_data': cred.get('credential_data', {})
            }
            processed_credentials.append(processed_cred)
        
        # Sort by issue date (newest first)
        processed_credentials.sort(
            key=lambda x: x.get('issue_date') or datetime.min,
            reverse=True
        )
        
        # Get statistics
        stats = {
            'total_credentials': len(processed_credentials),
            'active_credentials': len([c for c in processed_credentials if c['status'] == 'active']),
            'revoked_credentials': len([c for c in processed_credentials if c['is_revoked']]),
            'expired_credentials': len([c for c in processed_credentials if c['status'] == 'expired'])
        }
        
        # Log credentials access
        audit_service.log_action(
            action=AuditAction.CREDENTIAL_VIEW.value,
            success=True,
            user_id=current_user_id,
            endpoint=request.endpoint,
            additional_data={
                'credentials_count': stats['total_credentials'],
                'active_count': stats['active_credentials']
            }
        )
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'credentials': processed_credentials,
            'statistics': stats,
            'message': f'Retrieved {len(processed_credentials)} credentials'
        })), 200
        
    except Exception as e:
        current_app.logger.error(f"Credentials dashboard error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to load credentials'
        }), 500


@dashboard_bp.route('/government-interactions', methods=['GET'])
@jwt_required()
def dashboard_government_interactions():
    """
    Get detailed government interactions for the citizen.
    
    Returns:
    - Bills (taxes, fees, penalties)
    - Summons and legal notices
    - Government services history
    - Payment history and status
    """
    try:
        current_user_id = get_jwt_identity()
        current_user_claims = get_jwt()
        
        # Verify user role
        if current_user_claims.get('role') != 'citizen':
            return jsonify({
                'status': 'error',
                'message': 'Government interactions access restricted to citizens'
            }), 403
        
        # Get detailed interactions
        interactions = _get_detailed_government_interactions(current_user_id)
        
        # Log government interactions access
        audit_service.log_action(
            action=AuditAction.GOVERNMENT_DATA_VIEW.value,
            success=True,
            user_id=current_user_id,
            endpoint=request.endpoint,
            additional_data={
                'total_interactions': len(interactions),
                'interaction_types': list(set([i.get('type') for i in interactions]))
            }
        )
        
        return jsonify(safe_jsonify({
            'status': 'success',
            'interactions': interactions,
            'total_count': len(interactions),
            'message': f'Retrieved {len(interactions)} government interactions'
        })), 200
        
    except Exception as e:
        current_app.logger.error(f"Government interactions error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to load government interactions'
        }), 500


@dashboard_bp.route('/profile/upload-photo', methods=['POST'])
@jwt_required()
def dashboard_upload_photo():
    """
    Upload profile photo from dashboard.
    
    Handles both base64 and multipart file uploads.
    Redirects to main photo upload endpoint with proper error handling.
    """
    try:
        # Import the main upload function
        from app.routes.auth import upload_photo
        
        # Call the main upload function
        return upload_photo()
        
    except Exception as e:
        current_app.logger.error(f"Dashboard photo upload error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Photo upload failed from dashboard'
        }), 500


def _get_government_interactions_summary(user_id: str) -> Dict[str, int]:
    """Get summary count of government interactions."""
    try:
        user_object_id = ObjectId(user_id)
        
        # Count bills
        bills_count = mongo.db.bills.count_documents({'citizen_id': user_object_id})
        
        # Count summons
        summons_count = mongo.db.summons.count_documents({'citizen_id': user_object_id})
        
        # Count penalties
        penalties_count = mongo.db.penalties.count_documents({'citizen_id': user_object_id})
        
        # Count taxes
        taxes_count = mongo.db.taxes.count_documents({'citizen_id': user_object_id})
        
        return {
            'bills': bills_count,
            'summons': summons_count,
            'penalties': penalties_count,
            'taxes': taxes_count
        }
        
    except Exception as e:
        current_app.logger.error(f"Error getting government interactions summary: {str(e)}")
        return {
            'bills': 0,
            'summons': 0,
            'penalties': 0,
            'taxes': 0
        }


def _get_detailed_government_interactions(user_id: str) -> List[Dict[str, Any]]:
    """Get detailed government interactions."""
    try:
        user_object_id = ObjectId(user_id)
        interactions = []
        
        # Get bills
        bills = list(mongo.db.bills.find({'citizen_id': user_object_id}).sort('issue_date', -1))
        for bill in bills:
            interactions.append({
                'id': str(bill.get('_id')),
                'type': 'bill',
                'title': bill.get('bill_type', 'Bill'),
                'description': bill.get('description', ''),
                'amount': bill.get('amount'),
                'currency': bill.get('currency', 'ETB'),
                'due_date': bill.get('due_date'),
                'status': bill.get('status', 'pending'),
                'issue_date': bill.get('issue_date'),
                'issuer': bill.get('issuer_name', 'Government Authority')
            })
        
        # Get summons
        summons = list(mongo.db.summons.find({'citizen_id': user_object_id}).sort('issue_date', -1))
        for summon in summons:
            interactions.append({
                'id': str(summon.get('_id')),
                'type': 'summons',
                'title': summon.get('summons_type', 'Court Summons'),
                'description': summon.get('description', ''),
                'court_date': summon.get('court_date'),
                'location': summon.get('location', ''),
                'status': summon.get('status', 'pending'),
                'issue_date': summon.get('issue_date'),
                'issuer': summon.get('issuer_name', 'Court Authority')
            })
        
        # Get penalties
        penalties = list(mongo.db.penalties.find({'citizen_id': user_object_id}).sort('issue_date', -1))
        for penalty in penalties:
            interactions.append({
                'id': str(penalty.get('_id')),
                'type': 'penalty',
                'title': penalty.get('penalty_type', 'Penalty'),
                'description': penalty.get('description', ''),
                'amount': penalty.get('amount'),
                'currency': penalty.get('currency', 'ETB'),
                'due_date': penalty.get('due_date'),
                'status': penalty.get('status', 'pending'),
                'issue_date': penalty.get('issue_date'),
                'issuer': penalty.get('issuer_name', 'Government Authority')
            })
        
        # Get taxes
        taxes = list(mongo.db.taxes.find({'citizen_id': user_object_id}).sort('issue_date', -1))
        for tax in taxes:
            interactions.append({
                'id': str(tax.get('_id')),
                'type': 'tax',
                'title': tax.get('tax_type', 'Tax'),
                'description': tax.get('description', ''),
                'amount': tax.get('amount'),
                'currency': tax.get('currency', 'ETB'),
                'due_date': tax.get('due_date'),
                'status': tax.get('status', 'pending'),
                'issue_date': tax.get('issue_date'),
                'issuer': tax.get('issuer_name', 'Tax Authority')
            })
        
        # Sort all interactions by issue date (newest first)
        interactions.sort(
            key=lambda x: x.get('issue_date') or datetime.min,
            reverse=True
        )
        
        return interactions
        
    except Exception as e:
        current_app.logger.error(f"Error getting detailed government interactions: {str(e)}")
        return []


def _calculate_profile_completion(user_info: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate profile completion percentage."""
    try:
        profile = user_info.get('profile', {})
        
        # Required fields for complete profile
        required_fields = [
            'first_name', 'last_name', 'date_of_birth', 'city', 'country'
        ]
        
        # Optional but valuable fields
        optional_fields = [
            'middle_name', 'gender', 'phone', 'street_address', 'region', 'postal_code'
        ]
        
        # Check required fields
        completed_required = sum(1 for field in required_fields if profile.get(field))
        required_percentage = (completed_required / len(required_fields)) * 70  # 70% for required
        
        # Check optional fields
        completed_optional = sum(1 for field in optional_fields if profile.get(field))
        optional_percentage = (completed_optional / len(optional_fields)) * 20  # 20% for optional
        
        # Check face hash (photo upload)
        face_percentage = 10 if profile.get('face_hash') else 0  # 10% for photo
        
        total_percentage = required_percentage + optional_percentage + face_percentage
        
        missing_required = [field for field in required_fields if not profile.get(field)]
        suggestions = []
        
        if missing_required:
            suggestions.append(f"Complete required fields: {', '.join(missing_required)}")
        
        if not profile.get('face_hash'):
            suggestions.append("Upload a profile photo for verification")
        
        if completed_optional < len(optional_fields):
            suggestions.append("Add optional information for a complete profile")
        
        return {
            'percentage': round(total_percentage, 1),
            'required_completed': completed_required,
            'required_total': len(required_fields),
            'optional_completed': completed_optional,
            'optional_total': len(optional_fields),
            'has_photo': bool(profile.get('face_hash')),
            'suggestions': suggestions,
            'status': 'complete' if total_percentage >= 90 else 'incomplete'
        }
        
    except Exception as e:
        current_app.logger.error(f"Error calculating profile completion: {str(e)}")
        return {
            'percentage': 0,
            'status': 'error',
            'suggestions': ['Unable to calculate profile completion']
        }


def _get_recent_activities(user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Get recent user activities from audit logs."""
    try:
        user_object_id = ObjectId(user_id)
        
        # Query audit logs for recent activities
        activities = list(
            mongo.db.audit_logs.find({'user_id': user_object_id})
            .sort('timestamp', -1)
            .limit(limit)
        )
        
        processed_activities = []
        for activity in activities:
            processed_activities.append({
                'action': activity.get('action'),
                'timestamp': activity.get('timestamp'),
                'endpoint': activity.get('endpoint'),
                'success': activity.get('success', True),
                'description': _format_activity_description(activity)
            })
        
        return processed_activities
        
    except Exception as e:
        current_app.logger.error(f"Error getting recent activities: {str(e)}")
        return []


def _format_activity_description(activity: Dict[str, Any]) -> str:
    """Format activity description for display."""
    action = activity.get('action', 'unknown')
    success = activity.get('success', True)
    
    descriptions = {
        'login': 'Logged into account',
        'logout': 'Logged out of account',
        'profile_view': 'Viewed profile dashboard',
        'credential_view': 'Viewed credentials',
        'government_data_view': 'Viewed government interactions',
        'photo_upload': 'Uploaded profile photo',
        'credential_issue': 'New credential issued',
        'token_refresh': 'Refreshed authentication token'
    }
    
    base_description = descriptions.get(action, f'Performed {action}')
    
    if not success:
        base_description += ' (failed)'
    
    return base_description


def _get_last_verification_date(verification_history: List[Dict]) -> str:
    """Get the last verification date from history."""
    if not verification_history:
        return None
    
    latest = max(verification_history, key=lambda x: x.get('verified_at', datetime.min))
    return latest.get('verified_at')


def _calculate_account_age_days(created_at) -> int:
    """Calculate account age in days."""
    try:
        if isinstance(created_at, str):
            created_date = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
        else:
            created_date = created_at
        
        age = datetime.now() - created_date
        return age.days
        
    except Exception:
        return 0


# Error handlers
@dashboard_bp.errorhandler(401)
def handle_unauthorized(e):
    """Handle unauthorized access."""
    return jsonify({
        'status': 'error',
        'message': 'Authentication required for dashboard access'
    }), 401


@dashboard_bp.errorhandler(403)
def handle_forbidden(e):
    """Handle forbidden access."""
    return jsonify({
        'status': 'error',
        'message': 'Insufficient permissions for dashboard access'
    }), 403


@dashboard_bp.errorhandler(404)
def handle_not_found(e):
    """Handle not found errors."""
    return jsonify({
        'status': 'error',
        'message': 'Dashboard resource not found'
    }), 404 
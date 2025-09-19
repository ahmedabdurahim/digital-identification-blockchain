"""
Authentication and Authorization Decorators.

This module provides decorators for role-based access control (RBAC)
and user authentication in the Digital Identity Platform.
"""
from functools import wraps
from flask import jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from typing import Dict, Any, Optional, List, Union

from app.models.user import UserService
from app.models.audit import audit_service, AuditAction


def require_government(f):
    """
    Decorator that requires government role access.
    
    This decorator ensures that only users with 'government' role
    can access the decorated endpoint.
    """
    @wraps(f)
    @jwt_required()
    def decorated_function(*args, **kwargs):
        try:
            current_user_claims = get_jwt()
            user_role = current_user_claims.get('role')
            
            if user_role != 'government':
                audit_service.log_action(
                    action=AuditAction.PERMISSION_DENIED.value,
                    success=False,
                    error_message=f"Access denied: role '{user_role}' insufficient for government endpoint",
                    user_id=get_jwt_identity()
                )
                return jsonify({
                    'status': 'error',
                    'message': 'Government access required'
                }), 403
            
            return f(*args, **kwargs)
            
        except Exception as e:
            current_app.logger.error(f"Government role check failed: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': 'Authorization failed'
            }), 500
    
    return decorated_function


def require_citizen(f):
    """
    Decorator that requires citizen role access.
    
    This decorator ensures that only users with 'citizen' role
    can access the decorated endpoint.
    """
    @wraps(f)
    @jwt_required()
    def decorated_function(*args, **kwargs):
        try:
            current_user_claims = get_jwt()
            user_role = current_user_claims.get('role')
            
            if user_role != 'citizen':
                audit_service.log_action(
                    action=AuditAction.PERMISSION_DENIED.value,
                    success=False,
                    error_message=f"Access denied: role '{user_role}' insufficient for citizen endpoint",
                    user_id=get_jwt_identity()
                )
                return jsonify({
                    'status': 'error',
                    'message': 'Citizen access required'
                }), 403
            
            return f(*args, **kwargs)
            
        except Exception as e:
            current_app.logger.error(f"Citizen role check failed: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': 'Authorization failed'
            }), 500
    
    return decorated_function


def require_roles(allowed_roles: List[str]):
    """
    Decorator that requires one of the specified roles.
    
    Args:
        allowed_roles: List of roles that are allowed to access the endpoint
    
    Usage:
        @require_roles(['government', 'admin'])
        def some_endpoint():
            pass
    """
    def decorator(f):
        @wraps(f)
        @jwt_required()
        def decorated_function(*args, **kwargs):
            try:
                current_user_claims = get_jwt()
                user_role = current_user_claims.get('role')
                
                if user_role not in allowed_roles:
                    audit_service.log_action(
                        action=AuditAction.PERMISSION_DENIED.value,
                        success=False,
                        error_message=f"Access denied: role '{user_role}' not in allowed roles {allowed_roles}",
                        user_id=get_jwt_identity()
                    )
                    return jsonify({
                        'status': 'error',
                        'message': f'Access requires one of: {", ".join(allowed_roles)}'
                    }), 403
                
                return f(*args, **kwargs)
                
            except Exception as e:
                current_app.logger.error(f"Role check failed: {str(e)}")
                return jsonify({
                    'status': 'error',
                    'message': 'Authorization failed'
                }), 500
        
        return decorated_function
    return decorator


def require_citizen_or_self(user_id_param: str = 'user_id'):
    """
    Decorator that allows citizens to access only their own data.
    
    This decorator ensures that citizens can only access endpoints
    that relate to their own user ID.
    
    Args:
        user_id_param: Name of the parameter containing the user ID to check
    """
    def decorator(f):
        @wraps(f)
        @jwt_required()
        def decorated_function(*args, **kwargs):
            try:
                current_user_id = get_jwt_identity()
                current_user_claims = get_jwt()
                user_role = current_user_claims.get('role')
                
                # Government users can access any user data
                if user_role == 'government':
                    return f(*args, **kwargs)
                
                # Citizens can only access their own data
                if user_role == 'citizen':
                    target_user_id = kwargs.get(user_id_param)
                    
                    if not target_user_id:
                        return jsonify({
                            'status': 'error',
                            'message': 'User ID required'
                        }), 400
                    
                    if target_user_id != current_user_id:
                        audit_service.log_action(
                            action=AuditAction.PERMISSION_DENIED.value,
                            success=False,
                            error_message=f"Citizen {current_user_id} attempted to access data for {target_user_id}",
                            user_id=current_user_id
                        )
                        return jsonify({
                            'status': 'error',
                            'message': 'Access denied: can only access your own data'
                        }), 403
                
                return f(*args, **kwargs)
                
            except Exception as e:
                current_app.logger.error(f"Citizen self-access check failed: {str(e)}")
                return jsonify({
                    'status': 'error',
                    'message': 'Authorization failed'
                }), 500
        
        return decorated_function
    return decorator


def get_current_user_info() -> Optional[Dict[str, Any]]:
    """
    Get current user information from JWT token.
    
    Returns:
        Dictionary containing user information, or None if not authenticated
    """
    try:
        current_user_id = get_jwt_identity()
        if not current_user_id:
            return None
        
        user_service = UserService()
        user_info = user_service.get_user_by_id(current_user_id)
        
        if user_info:
            # Remove sensitive information
            user_info.pop('password_hash', None)
            return user_info
        
        return None
        
    except Exception as e:
        current_app.logger.error(f"Failed to get current user info: {str(e)}")
        return None


def audit_endpoint(action: str, success_message: str = None):
    """
    Decorator to automatically audit endpoint access.
    
    Args:
        action: The audit action to log
        success_message: Custom success message for the audit log
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_id = None
            try:
                user_id = get_jwt_identity()
            except Exception:
                pass
            
            try:
                result = f(*args, **kwargs)
                
                # Log successful access
                audit_service.log_action(
                    action=action,
                    success=True,
                    user_id=user_id,
                    additional_data={
                        'message': success_message or f'Successfully accessed {f.__name__}'
                    }
                )
                
                return result
                
            except Exception as e:
                # Log failed access
                audit_service.log_action(
                    action=action,
                    success=False,
                    error_message=str(e),
                    user_id=user_id
                )
                raise
        
        return decorated_function
    return decorator


def require_active_user(f):
    """
    Decorator that requires the user to be active (not disabled/suspended).
    """
    @wraps(f)
    @jwt_required()
    def decorated_function(*args, **kwargs):
        try:
            current_user_id = get_jwt_identity()
            user_service = UserService()
            user_info = user_service.get_user_by_id(current_user_id)
            
            if not user_info:
                return jsonify({
                    'status': 'error',
                    'message': 'User not found'
                }), 404
            
            if not user_info.get('is_active', True):
                audit_service.log_action(
                    action=AuditAction.PERMISSION_DENIED.value,
                    success=False,
                    error_message="Inactive user attempted access",
                    user_id=current_user_id
                )
                return jsonify({
                    'status': 'error',
                    'message': 'Account is not active'
                }), 403
            
            return f(*args, **kwargs)
            
        except Exception as e:
            current_app.logger.error(f"Active user check failed: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': 'User status verification failed'
            }), 500
    
    return decorated_function


def require_verified_user(f):
    """
    Decorator that requires the user to be verified.
    """
    @wraps(f)
    @jwt_required()
    def decorated_function(*args, **kwargs):
        try:
            current_user_id = get_jwt_identity()
            user_service = UserService()
            user_info = user_service.get_user_by_id(current_user_id)
            
            if not user_info:
                return jsonify({
                    'status': 'error',
                    'message': 'User not found'
                }), 404
            
            if not user_info.get('is_verified', False):
                return jsonify({
                    'status': 'error',
                    'message': 'Account verification required',
                    'action_required': 'Please complete account verification'
                }), 403
            
            return f(*args, **kwargs)
            
        except Exception as e:
            current_app.logger.error(f"Verified user check failed: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': 'User verification check failed'
            }), 500
    
    return decorated_function 
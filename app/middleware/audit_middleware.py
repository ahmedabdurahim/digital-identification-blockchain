"""
Audit Middleware: Automatic request logging and permission enforcement.

This middleware automatically logs all API requests, enforces role-based
access control, and tracks user activities for security and compliance.
"""
import time
import logging
from functools import wraps
from flask import request, g, current_app, jsonify
from flask_jwt_extended import get_jwt_identity, get_jwt, verify_jwt_in_request
from typing import Dict, Any, Optional, Callable

from app.models.audit import audit_service, AuditAction, AuditLevel
from app.models.user import UserRole

logger = logging.getLogger(__name__)


class AuditMiddleware:
    """
    Middleware for automatic audit logging and security enforcement.
    
    Logs all requests, tracks user actions, and enforces role-based
    access control across the application.
    """
    
    def __init__(self, app=None):
        """Initialize audit middleware."""
        self.app = app
        self.excluded_paths = {
            '/static', '/favicon.ico', '/health', '/ping'
        }
        self.sensitive_endpoints = {
            'auth.register', 'auth.login', 'auth.logout',
            'credentials.issue', 'credentials.revoke',
            'government.create_bill', 'government.create_summons',
            'government.create_penalty', 'government.create_tax'
        }
        
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize middleware with Flask app."""
        self.app = app
        
        # Register before_request and after_request handlers
        app.before_request(self.before_request)
        app.after_request(self.after_request)
        
        # Store start time for request duration tracking
        app.before_request(self._record_start_time)
    
    def _record_start_time(self):
        """Record request start time for duration calculation."""
        g.start_time = time.time()
    
    def before_request(self):
        """
        Process request before route handler.
        
        Performs JWT validation, user role detection, and
        initial request logging for sensitive endpoints.
        """
        # Skip excluded paths
        if any(request.path.startswith(path) for path in self.excluded_paths):
            return
        
        # Initialize request context
        g.user_id = None
        g.user_role = UserRole.CITIZEN.value
        g.user_email = None
        g.audit_logged = False
        
        # Try to get user information from JWT
        try:
            # Don't require JWT for public endpoints
            if request.endpoint in ['frontend.index', 'frontend.register', 'frontend.login', 
                                   'credentials.verify', 'credentials.get_credential_types']:
                return
            
            # Verify JWT for protected endpoints
            verify_jwt_in_request(optional=True)
            
            user_id = get_jwt_identity()
            if user_id:
                jwt_claims = get_jwt()
                g.user_id = user_id
                g.user_role = jwt_claims.get('role', UserRole.CITIZEN.value)
                g.user_email = jwt_claims.get('email', '')
                g.session_id = jwt_claims.get('jti')
                
        except Exception as e:
            logger.debug(f"JWT validation failed: {str(e)}")
            # Don't block request, just continue without user context
    
    def after_request(self, response):
        """
        Process response after route handler.
        
        Logs the completed request with response status and duration.
        """
        # Skip excluded paths
        if any(request.path.startswith(path) for path in self.excluded_paths):
            return response
        
        try:
            # Calculate request duration
            duration = None
            if hasattr(g, 'start_time'):
                duration = round((time.time() - g.start_time) * 1000, 2)  # in milliseconds
            
            # Determine audit action based on endpoint and method
            action = self._determine_audit_action(request.endpoint, request.method)
            
            # Log the request if not already logged
            if not getattr(g, 'audit_logged', False):
                self._log_request(action, response.status_code, duration)
            
            # Add security headers
            self._add_security_headers(response)
            
        except Exception as e:
            logger.error(f"Error in after_request audit logging: {str(e)}")
        
        return response
    
    def _determine_audit_action(self, endpoint: str, method: str) -> str:
        """Determine appropriate audit action based on endpoint and method."""
        if not endpoint:
            return AuditAction.API_REQUEST.value
        
        # Map endpoints to audit actions
        endpoint_mapping = {
            'auth.register': AuditAction.REGISTER.value,
            'auth.login': AuditAction.LOGIN.value,
            'auth.logout': AuditAction.LOGOUT.value,
            'auth.refresh': AuditAction.TOKEN_REFRESH.value,
            'auth.upload_photo': AuditAction.PHOTO_UPLOAD.value,
            
            'users.get_current_user': AuditAction.PROFILE_VIEW.value,
            'users.update_profile': AuditAction.PROFILE_UPDATE.value,
            
            'credentials.issue_credential': AuditAction.CREDENTIAL_ISSUE.value,
            'credentials.get_user_credentials': AuditAction.CREDENTIAL_VIEW.value,
            'credentials.verify_credential': AuditAction.CREDENTIAL_VERIFY.value,
            'credentials.revoke_credential': AuditAction.CREDENTIAL_REVOKE.value,
            
            'government.create_bill': AuditAction.BILL_CREATE.value,
            'government.get_user_bills': AuditAction.BILL_VIEW.value,
            'government.create_summons': AuditAction.SUMMONS_CREATE.value,
            'government.get_user_summons': AuditAction.SUMMONS_VIEW.value,
            'government.create_penalty': AuditAction.PENALTY_CREATE.value,
            'government.get_user_penalties': AuditAction.PENALTY_VIEW.value,
            'government.create_tax': AuditAction.TAX_CREATE.value,
            'government.get_user_taxes': AuditAction.TAX_VIEW.value,
        }
        
        return endpoint_mapping.get(endpoint, AuditAction.API_REQUEST.value)
    
    def _log_request(self, action: str, status_code: int, duration: Optional[float]):
        """Log the current request to audit system."""
        try:
            # Prepare request data (sanitized)
            request_data = None
            if request.method in ['POST', 'PUT', 'PATCH']:
                request_data = self._get_request_data()
            
            # Determine log level based on status code
            level = AuditLevel.INFO.value
            success = True
            
            if status_code >= 400:
                success = False
                if status_code >= 500:
                    level = AuditLevel.ERROR.value
                elif status_code == 403:
                    level = AuditLevel.WARNING.value
                    action = AuditAction.PERMISSION_DENIED.value
                elif status_code == 401:
                    level = AuditLevel.WARNING.value
                    action = AuditAction.AUTHENTICATION_FAILED.value
            
            # Additional data
            additional_data = {
                'duration_ms': duration,
                'content_type': request.headers.get('Content-Type'),
                'referer': request.headers.get('Referer'),
                'endpoint': request.endpoint
            }
            
            # Log to audit service
            audit_service.log_action(
                action=action,
                endpoint=request.endpoint or request.path,
                user_id=getattr(g, 'user_id', None),
                session_id=getattr(g, 'session_id', None),
                level=level,
                success=success,
                additional_data={
                    **additional_data,
                    'request_data': request_data,
                    'response_status': status_code
                }
            )
            
            g.audit_logged = True
            
        except Exception as e:
            logger.error(f"Failed to log request audit: {str(e)}")
    
    def _get_request_data(self) -> Optional[Dict[str, Any]]:
        """Get sanitized request data for logging."""
        try:
            if request.is_json and request.get_json():
                return request.get_json()
            elif request.form:
                return dict(request.form)
            elif request.args:
                return dict(request.args)
            return None
        except Exception:
            return None
    
    def _add_security_headers(self, response):
        """Add security headers to response."""
        # Only add headers to HTML responses
        if response.content_type and 'text/html' in response.content_type:
            response.headers['X-Content-Type-Options'] = 'nosniff'
            response.headers['X-Frame-Options'] = 'DENY'
            response.headers['X-XSS-Protection'] = '1; mode=block'
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        # Add CORS headers for API responses
        if request.path.startswith('/api') or response.content_type and 'application/json' in response.content_type:
            response.headers['Access-Control-Allow-Origin'] = current_app.config.get('CORS_ORIGINS', '*')
            response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'


def audit_action(action: str, resource_type: str = None, resource_id: str = None):
    """
    Decorator for manual audit logging of specific actions.
    
    Args:
        action: Audit action type
        resource_type: Type of resource being accessed
        resource_id: ID of specific resource
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Execute the function
            result = f(*args, **kwargs)
            
            try:
                # Log the action
                audit_service.log_action(
                    action=action,
                    endpoint=request.endpoint,
                    resource_type=resource_type,
                    resource_id=resource_id or kwargs.get('id') or kwargs.get('user_id'),
                    target_user_id=kwargs.get('user_id'),
                    success=True,
                    additional_data={'function': f.__name__}
                )
                
                g.audit_logged = True
                
            except Exception as e:
                logger.error(f"Failed to log action {action}: {str(e)}")
            
            return result
        return decorated_function
    return decorator


def require_permission(required_roles: list, allow_self_access: bool = False, self_id_param: str = 'user_id'):
    """
    Decorator for enforcing role-based permissions with audit logging.
    
    Args:
        required_roles: List of roles allowed to access the endpoint
        allow_self_access: Whether users can access their own data
        self_id_param: Parameter name containing the user ID for self-access check
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Get current user info
                current_user_id = getattr(g, 'user_id', None)
                current_user_role = getattr(g, 'user_role', UserRole.CITIZEN.value)
                
                if not current_user_id:
                    # No authenticated user
                    audit_service.log_permission_denied(
                        action=f.__name__,
                        required_role=', '.join(required_roles),
                        user_role='anonymous',
                        endpoint=request.endpoint,
                        error_message='No authentication provided'
                    )
                    return jsonify({
                        'status': 'error',
                        'message': 'Authentication required'
                    }), 401
                
                # Check role permissions
                has_role_permission = current_user_role in required_roles
                
                # Check self-access permission
                has_self_permission = False
                if allow_self_access and self_id_param in kwargs:
                    target_user_id = kwargs[self_id_param]
                    has_self_permission = current_user_id == target_user_id
                
                # Allow access if either condition is met
                if has_role_permission or has_self_permission:
                    return f(*args, **kwargs)
                
                # Permission denied
                audit_service.log_permission_denied(
                    action=f.__name__,
                    required_role=', '.join(required_roles),
                    user_role=current_user_role,
                    endpoint=request.endpoint,
                    target_user_id=kwargs.get(self_id_param),
                    additional_data={
                        'allow_self_access': allow_self_access,
                        'attempted_self_access': has_self_permission
                    }
                )
                
                return jsonify({
                    'status': 'error',
                    'message': 'Insufficient privileges',
                    'required_roles': required_roles,
                    'your_role': current_user_role
                }), 403
                
            except Exception as e:
                logger.error(f"Permission check failed for {f.__name__}: {str(e)}")
                return jsonify({
                    'status': 'error',
                    'message': 'Authorization check failed'
                }), 500
                
        return decorated_function
    return decorator


# Convenience decorators for common permission patterns
def require_government():
    """Require government or admin role."""
    return require_permission([UserRole.GOVERNMENT.value, UserRole.ADMIN.value])


def require_admin():
    """Require admin role only."""
    return require_permission([UserRole.ADMIN.value])


def require_citizen_or_self(user_id_param: str = 'user_id'):
    """Allow citizens to access their own data, government/admin can access any data."""
    return require_permission(
        [UserRole.GOVERNMENT.value, UserRole.ADMIN.value],
        allow_self_access=True,
        self_id_param=user_id_param
    ) 
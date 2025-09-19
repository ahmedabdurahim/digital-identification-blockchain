"""
Audit Logging System: Comprehensive activity tracking and security monitoring.

This module provides audit logging functionality for tracking all user actions,
API requests, and system events in the digital identity platform.
"""
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from enum import Enum
from flask import current_app, request, g
from flask_jwt_extended import get_jwt_identity, get_jwt

from app.extensions import mongo

logger = logging.getLogger(__name__)


class AuditAction(Enum):
    """Standard audit action types."""
    
    # Authentication Actions
    LOGIN = "login"
    LOGOUT = "logout"
    REGISTER = "register"
    TOKEN_REFRESH = "token_refresh"
    
    # Profile Actions
    PROFILE_VIEW = "profile_view"
    PROFILE_UPDATE = "profile_update"
    PHOTO_UPLOAD = "photo_upload"
    
    # Credential Actions
    CREDENTIAL_ISSUE = "credential_issue"
    CREDENTIAL_VIEW = "credential_view"
    CREDENTIAL_VERIFY = "credential_verify"
    CREDENTIAL_REVOKE = "credential_revoke"
    
    # Government Actions
    GOVERNMENT_DATA_VIEW = "government_data_view"
    BILL_CREATE = "bill_create"
    BILL_VIEW = "bill_view"
    SUMMONS_CREATE = "summons_create"
    SUMMONS_VIEW = "summons_view"
    PENALTY_CREATE = "penalty_create"
    PENALTY_VIEW = "penalty_view"
    TAX_CREATE = "tax_create"
    TAX_VIEW = "tax_view"
    
    # DID Actions
    DID_CREATE = "did_create"
    DID_ANCHOR = "did_anchor"
    DID_VIEW = "did_view"
    
    # System Actions
    API_REQUEST = "api_request"
    PERMISSION_DENIED = "permission_denied"
    AUTHENTICATION_FAILED = "authentication_failed"


class AuditLevel(Enum):
    """Audit event severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass
class AuditLogEntry:
    """
    Data class representing a single audit log entry.
    
    Contains all information needed to track user actions, API requests,
    and system events for security monitoring and compliance.
    """
    action: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    endpoint: Optional[str] = None
    method: Optional[str] = None
    success: bool = True
    error_message: Optional[str] = None
    additional_data: Dict[str, Any] = field(default_factory=dict)
    level: str = AuditLevel.INFO.value
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert audit entry to dictionary for MongoDB storage."""
        return {
            'action': self.action,
            'timestamp': self.timestamp,
            'user_id': self.user_id,
            'session_id': self.session_id,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'endpoint': self.endpoint,
            'method': self.method,
            'success': self.success,
            'error_message': self.error_message,
            'additional_data': self.additional_data,
            'level': self.level
        }


class AuditService:
    """
    Service for managing audit logs and tracking user activities.
    
    Provides methods to log events, retrieve audit history, and generate
    security reports for compliance and monitoring purposes.
    """
    
    def __init__(self):
        """Initialize audit service."""
        self.collection = mongo.db.audit_logs
        
        # Ensure indexes for performance
        try:
            self.collection.create_index('timestamp')
            self.collection.create_index('user_id')
            self.collection.create_index('action')
            self.collection.create_index([('user_id', 1), ('timestamp', -1)])
        except Exception as e:
            logger.error(f"Failed to create audit log indexes: {str(e)}")
    
    def log_action(
        self,
        action: str,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        endpoint: Optional[str] = None,
        method: Optional[str] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        additional_data: Optional[Dict[str, Any]] = None,
        level: str = AuditLevel.INFO.value
    ) -> bool:
        """
        Log an audit event.
        
        Args:
            action: The action being performed
            user_id: ID of the user performing the action
            session_id: Session or JWT ID
            endpoint: API endpoint accessed
            method: HTTP method used
            success: Whether the action was successful
            error_message: Error message if action failed
            additional_data: Additional context data
            level: Severity level of the event
            
        Returns:
            bool: True if logged successfully, False otherwise
        """
        try:
            # Get request context if available
            if request:
                ip_address = request.environ.get('HTTP_X_REAL_IP', request.remote_addr)
                user_agent = request.headers.get('User-Agent', 'Unknown')
                endpoint = endpoint or request.endpoint
                method = method or request.method
            else:
                ip_address = None
                user_agent = None
            
            # Get user context if available
            if not user_id:
                try:
                    user_id = get_jwt_identity()
                except Exception:
                    pass
            
            if not session_id:
                try:
                    jwt_data = get_jwt()
                    session_id = jwt_data.get('jti')
                except Exception:
                    pass
            
            # Create audit entry
            entry = AuditLogEntry(
                action=action,
                user_id=user_id,
                session_id=session_id,
                ip_address=ip_address,
                user_agent=user_agent,
                endpoint=endpoint,
                method=method,
                success=success,
                error_message=error_message,
                additional_data=additional_data or {},
                level=level
            )
            
            # Store in MongoDB
            result = self.collection.insert_one(entry.to_dict())
            
            if result.inserted_id:
                logger.debug(f"Audit log created: {action} for user {user_id}")
                return True
            else:
                logger.error(f"Failed to insert audit log for action: {action}")
                return False
                
        except Exception as e:
            logger.error(f"Audit logging failed for action {action}: {str(e)}")
            return False
    
    def get_user_logs(
        self,
        user_id: str,
        limit: int = 100,
        skip: int = 0,
        action_filter: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve audit logs for a specific user.
        
        Args:
            user_id: User ID to filter by
            limit: Maximum number of logs to return
            skip: Number of logs to skip (for pagination)
            action_filter: Filter by specific action type
            start_date: Filter logs after this date
            end_date: Filter logs before this date
            
        Returns:
            List of audit log entries
        """
        try:
            query = {'user_id': user_id}
            
            if action_filter:
                query['action'] = action_filter
            
            if start_date or end_date:
                date_query = {}
                if start_date:
                    date_query['$gte'] = start_date
                if end_date:
                    date_query['$lte'] = end_date
                query['timestamp'] = date_query
            
            cursor = self.collection.find(query).sort('timestamp', -1).limit(limit).skip(skip)
            return list(cursor)
            
        except Exception as e:
            logger.error(f"Failed to retrieve user logs for {user_id}: {str(e)}")
            return []
    
    def get_system_logs(
        self,
        limit: int = 100,
        skip: int = 0,
        level_filter: Optional[str] = None,
        action_filter: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve system-wide audit logs.
        
        Args:
            limit: Maximum number of logs to return
            skip: Number of logs to skip (for pagination)
            level_filter: Filter by severity level
            action_filter: Filter by specific action type
            start_date: Filter logs after this date
            end_date: Filter logs before this date
            
        Returns:
            List of audit log entries
        """
        try:
            query = {}
            
            if level_filter:
                query['level'] = level_filter
            
            if action_filter:
                query['action'] = action_filter
            
            if start_date or end_date:
                date_query = {}
                if start_date:
                    date_query['$gte'] = start_date
                if end_date:
                    date_query['$lte'] = end_date
                query['timestamp'] = date_query
            
            cursor = self.collection.find(query).sort('timestamp', -1).limit(limit).skip(skip)
            return list(cursor)
            
        except Exception as e:
            logger.error(f"Failed to retrieve system logs: {str(e)}")
            return []
    
    def get_audit_statistics(
        self,
        user_id: Optional[str] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Generate audit statistics for the specified period.
        
        Args:
            user_id: User ID to filter by (None for system-wide stats)
            days: Number of days to include in statistics
            
        Returns:
            Dictionary containing audit statistics
        """
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            match_stage = {'timestamp': {'$gte': start_date}}
            if user_id:
                match_stage['user_id'] = user_id
            
            pipeline = [
                {'$match': match_stage},
                {'$group': {
                    '_id': '$action',
                    'count': {'$sum': 1},
                    'success_count': {'$sum': {'$cond': ['$success', 1, 0]}},
                    'failure_count': {'$sum': {'$cond': ['$success', 0, 1]}}
                }},
                {'$sort': {'count': -1}}
            ]
            
            action_stats = list(self.collection.aggregate(pipeline))
            
            # Total counts
            total_pipeline = [
                {'$match': match_stage},
                {'$group': {
                    '_id': None,
                    'total_events': {'$sum': 1},
                    'total_success': {'$sum': {'$cond': ['$success', 1, 0]}},
                    'total_failures': {'$sum': {'$cond': ['$success', 0, 1]}},
                    'unique_users': {'$addToSet': '$user_id'}
                }},
                {'$project': {
                    'total_events': 1,
                    'total_success': 1,
                    'total_failures': 1,
                    'unique_users': {'$size': '$unique_users'}
                }}
            ]
            
            total_stats = list(self.collection.aggregate(total_pipeline))
            total_data = total_stats[0] if total_stats else {}
            
            return {
                'period_days': days,
                'start_date': start_date.isoformat(),
                'total_events': total_data.get('total_events', 0),
                'total_success': total_data.get('total_success', 0),
                'total_failures': total_data.get('total_failures', 0),
                'unique_users': total_data.get('unique_users', 0),
                'action_breakdown': action_stats,
                'success_rate': (total_data.get('total_success', 0) / max(total_data.get('total_events', 1), 1)) * 100
            }
            
        except Exception as e:
            logger.error(f"Failed to generate audit statistics: {str(e)}")
            return {
                'period_days': days,
                'error': str(e),
                'total_events': 0
            }
    
    def cleanup_old_logs(self, days_to_keep: int = 90) -> int:
        """
        Clean up old audit logs to manage database size.
        
        Args:
            days_to_keep: Number of days of logs to retain
            
        Returns:
            Number of deleted log entries
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
            
            result = self.collection.delete_many({
                'timestamp': {'$lt': cutoff_date}
            })
            
            deleted_count = result.deleted_count
            logger.info(f"Cleaned up {deleted_count} old audit log entries")
            
            return deleted_count
            
        except Exception as e:
            logger.error(f"Failed to cleanup old audit logs: {str(e)}")
            return 0


# Global audit service instance
audit_service = AuditService() 
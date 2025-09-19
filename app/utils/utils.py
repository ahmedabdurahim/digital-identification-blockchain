"""
Utility functions for the Digital Identity Platform.

This module contains helper functions for data conversion, serialization,
and common operations used across the application.
"""
import numpy as np
from datetime import datetime
from bson import ObjectId
from typing import Any, Dict, List, Union


def to_json_serializable(obj: Any) -> Any:
    """
    Convert an object to a JSON-serializable format.
    
    Handles common non-serializable types:
    - numpy.int32, numpy.int64 -> int
    - numpy.float32, numpy.float64 -> float
    - numpy.ndarray -> list
    - datetime -> ISO format string
    - ObjectId -> string
    - Dict with non-serializable values -> recursively converted dict
    - List with non-serializable values -> recursively converted list
    
    Args:
        obj: Object to convert
        
    Returns:
        JSON-serializable version of the object
    """
    if obj is None:
        return None
    
    # Handle numpy types
    if isinstance(obj, (np.int32, np.int64, np.integer)):
        return int(obj)
    elif isinstance(obj, (np.float32, np.float64, np.floating)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, np.bool_):
        return bool(obj)
    
    # Handle datetime
    elif isinstance(obj, datetime):
        return obj.isoformat()
    
    # Handle MongoDB ObjectId
    elif isinstance(obj, ObjectId):
        return str(obj)
    
    # Handle dictionaries recursively
    elif isinstance(obj, dict):
        return {key: to_json_serializable(value) for key, value in obj.items()}
    
    # Handle lists and tuples recursively
    elif isinstance(obj, (list, tuple)):
        return [to_json_serializable(item) for item in obj]
    
    # Handle sets
    elif isinstance(obj, set):
        return [to_json_serializable(item) for item in obj]
    
    # Return as-is for JSON-serializable types
    return obj


def safe_jsonify(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Safely convert a dictionary to JSON-serializable format.
    
    This is a convenience wrapper around to_json_serializable for
    dictionaries commonly returned by Flask routes.
    
    Args:
        data: Dictionary to convert
        
    Returns:
        JSON-serializable dictionary
    """
    return to_json_serializable(data)


def validate_email(email: str) -> bool:
    """
    Basic email validation.
    
    Args:
        email: Email address to validate
        
    Returns:
        True if email appears valid, False otherwise
    """
    if not email or '@' not in email or '.' not in email:
        return False
    
    parts = email.split('@')
    if len(parts) != 2:
        return False
    
    local, domain = parts
    if not local or not domain:
        return False
    
    if '.' not in domain:
        return False
    
    return True


def truncate_string(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate a string to a maximum length with optional suffix.
    
    Args:
        text: String to truncate
        max_length: Maximum length including suffix
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated string
    """
    if not text or len(text) <= max_length:
        return text
    
    if len(suffix) >= max_length:
        return text[:max_length]
    
    return text[:max_length - len(suffix)] + suffix


def format_national_id(national_id: str) -> str:
    """
    Format national ID for display.
    
    Args:
        national_id: Raw national ID
        
    Returns:
        Formatted national ID
    """
    if not national_id:
        return ""
    
    # Remove any existing formatting
    clean_id = ''.join(c for c in national_id if c.isalnum())
    
    # Format as ET-XXXX-XXXX-XXXX for Ethiopian IDs
    if clean_id.startswith('ET') and len(clean_id) >= 14:
        return f"{clean_id[:2]}-{clean_id[2:6]}-{clean_id[6:10]}-{clean_id[10:14]}"
    
    return clean_id


def mask_sensitive_data(data: str, visible_chars: int = 4) -> str:
    """
    Mask sensitive data showing only the last few characters.
    
    Args:
        data: Sensitive data to mask
        visible_chars: Number of characters to leave visible
        
    Returns:
        Masked string
    """
    if not data or len(data) <= visible_chars:
        return "*" * len(data) if data else ""
    
    mask_length = len(data) - visible_chars
    return "*" * mask_length + data[-visible_chars:] 
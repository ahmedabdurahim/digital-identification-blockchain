"""
App Config: Set secret keys, MongoDB URI, JWT settings, blockchain provider, etc.
"""
import os
from datetime import timedelta

class Config:
    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY', 'super-secret-key')
    
    # MongoDB settings (replaces SQLAlchemy)
    MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/digitalid')
    
    # JWT settings
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-key')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)  # Tokens expire after 24 hours
    JWT_ALGORITHM = 'HS256'
    
    # Password hashing settings
    PASSWORD_HASH_METHOD = 'pbkdf2:sha256'
    PASSWORD_SALT_LENGTH = 16
    
    # Blockchain provider settings
    BLOCKCHAIN_PROVIDER = os.environ.get('BLOCKCHAIN_PROVIDER', 'mock')
    
    # Debug mode
    DEBUG = os.environ.get('DEBUG', 'True').lower() == 'true'
    
    # API settings
    JSONIFY_PRETTYPRINT_REGULAR = True  # Pretty print JSON responses
    
    # Security settings
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Face recognition settings
    FACE_HASH_SECRET = os.environ.get('FACE_HASH_SECRET', 'face-recognition-secret-key')
    MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10MB max file size
    
    # ACA-Py Configuration
    ACA_PY_ADMIN_URL = os.environ.get('ACA_PY_ADMIN_URL', 'http://localhost:8030')
    ACA_PY_ADMIN_API_KEY = os.environ.get('ACA_PY_ADMIN_API_KEY')  # Optional
    ACA_PY_INBOUND_URL = os.environ.get('ACA_PY_INBOUND_URL', 'http://localhost:8020')
    
    # ACA-Py Configuration
    ACA_PY_ADMIN_URL = os.environ.get('ACA_PY_ADMIN_URL', 'http://localhost:8030')
    ACA_PY_ADMIN_API_KEY = os.environ.get('ACA_PY_ADMIN_API_KEY')  # Optional
    ACA_PY_INBOUND_URL = os.environ.get('ACA_PY_INBOUND_URL', 'http://localhost:8020')

    # ACA-Py Configuration
    ACA_PY_ADMIN_URL = os.environ.get('ACA_PY_ADMIN_URL', 'http://localhost:8030')
    ACA_PY_ADMIN_API_KEY = os.environ.get('ACA_PY_ADMIN_API_KEY')  # Optional
    ACA_PY_INBOUND_URL = os.environ.get('ACA_PY_INBOUND_URL', 'http://localhost:8020')

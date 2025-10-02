"""
App Config: Set secret keys, MongoDB URI, JWT settings, Algorand blockchain settings, etc.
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
    
    # Blockchain provider settings (now using Algorand)
    BLOCKCHAIN_PROVIDER = 'algorand'
    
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
    
    # Algorand Blockchain Configuration
    ALGOD_API_URL = os.environ.get('ALGOD_API_URL', 'https://testnet-api.algonode.cloud')
    ALGOD_API_TOKEN = os.environ.get('ALGOD_API_TOKEN', '')  # Many public nodes don't require tokens
    ALGORAND_NETWORK = os.environ.get('ALGORAND_NETWORK', 'TestNet')  # TestNet or MainNet
    
    # Algorand transaction settings
    ALGORAND_MIN_BALANCE_MICRO_ALGOS = int(os.environ.get('ALGORAND_MIN_BALANCE_MICRO_ALGOS', '100000'))  # 0.1 ALGO
    ALGORAND_TRANSACTION_FEE_MICRO_ALGOS = int(os.environ.get('ALGORAND_TRANSACTION_FEE_MICRO_ALGOS', '1000'))  # Standard fee
    
    # Blockchain fallback settings
    BLOCKCHAIN_REQUIRED = os.environ.get('BLOCKCHAIN_REQUIRED', 'False').lower() == 'true'  # If True, fail if blockchain unavailable
    
    # Algorand Funding Configuration
    TESTNET_AUTO_FUND = os.environ.get('TESTNET_AUTO_FUND', 'True').lower() == 'true'  # Auto-fund TestNet accounts
    ENABLE_AUTO_FUNDING = os.environ.get('ENABLE_AUTO_FUNDING', 'True').lower() == 'true'  # Master switch for auto-funding
    TREASURY_PRIVATE_KEY = os.environ.get('TREASURY_PRIVATE_KEY')  # Government treasury account for MainNet funding
    
    # Funding limits and security
    MAX_FUNDING_REQUESTS_PER_HOUR = int(os.environ.get('MAX_FUNDING_REQUESTS_PER_HOUR', '100'))
    FUNDING_COOLDOWN_MINUTES = int(os.environ.get('FUNDING_COOLDOWN_MINUTES', '5'))
    TREASURY_FUNDING_AMOUNT_MICRO_ALGOS = int(os.environ.get('TREASURY_FUNDING_AMOUNT_MICRO_ALGOS', '200000'))  # 0.2 ALGO

"""
User Model: MongoDB document model for citizen authentication and identity management.

This module provides the User class for managing citizen accounts, authentication,
and their comprehensive profiles in the digital identity platform.
"""
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Dict, Any, Optional
from werkzeug.security import generate_password_hash, check_password_hash
from flask import current_app
from enum import Enum
import random
import string

from app.extensions import mongo


class UserRole(Enum):
    """User roles in the system."""
    CITIZEN = "citizen"
    GOVERNMENT = "government"
    ADMIN = "admin"


@dataclass
class CitizenProfile:
    """
    Comprehensive citizen profile data structure.
    
    Contains all personal information required for digital identity verification.
    """
    first_name: str
    last_name: str
    middle_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None  # 'M', 'F', 'Other'
    
    # Address information
    street_address: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None  # State/Province
    postal_code: Optional[str] = None
    country: str = "ET"  # Default to Ethiopia
    
    # Contact information
    phone: Optional[str] = None
    
    # Government identification
    national_id: Optional[str] = None  # Auto-generated unique 12-digit ID
    
    # Biometric data (hashed for privacy)
    face_hash: Optional[str] = None  # Hashed face encoding for verification
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert profile to dictionary for MongoDB storage."""
        return {
            'first_name': self.first_name,
            'middle_name': self.middle_name,
            'last_name': self.last_name,
            'date_of_birth': self.date_of_birth.isoformat() if self.date_of_birth else None,
            'gender': self.gender,
            'street_address': self.street_address,
            'city': self.city,
            'region': self.region,
            'postal_code': self.postal_code,
            'country': self.country,
            'phone': self.phone,
            'national_id': self.national_id,
            'face_hash': self.face_hash
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CitizenProfile':
        """Create CitizenProfile from dictionary."""
        # Handle date parsing
        dob = data.get('date_of_birth')
        if dob and isinstance(dob, str):
            try:
                dob = datetime.fromisoformat(dob).date()
            except ValueError:
                dob = None
        
        return cls(
            first_name=data.get('first_name', ''),
            middle_name=data.get('middle_name'),
            last_name=data.get('last_name', ''),
            date_of_birth=dob,
            gender=data.get('gender'),
            street_address=data.get('street_address'),
            city=data.get('city'),
            region=data.get('region'),
            postal_code=data.get('postal_code'),
            country=data.get('country', 'ET'),
            phone=data.get('phone'),
            national_id=data.get('national_id'),
            face_hash=data.get('face_hash')
        )
    
    def get_full_name(self) -> str:
        """Get formatted full name."""
        parts = [self.first_name]
        if self.middle_name:
            parts.append(self.middle_name)
        parts.append(self.last_name)
        return ' '.join(parts)
    
    def get_display_name(self) -> str:
        """Get display name (first + last)."""
        return f"{self.first_name} {self.last_name}"


@dataclass
class User:
    """
    Enhanced user model for MongoDB storage with comprehensive citizen profile.
    
    Represents a citizen in the digital identity platform with authentication
    credentials, personal profile, and reference to their DID.
    """
    email: str
    password_hash: str
    profile: CitizenProfile
    did_id: Optional[str] = None  # Reference to the user's main DID
    role: str = UserRole.CITIZEN.value  # User role (citizen, government, admin)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    is_active: bool = True
    is_verified: bool = False  # Whether identity has been verified
    verification_level: str = "basic"  # basic, enhanced, premium
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert user to dictionary for MongoDB storage."""
        return {
            'email': self.email,
            'password_hash': self.password_hash,
            'profile': self.profile.to_dict(),
            'did_id': self.did_id,
            'role': self.role,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'verification_level': self.verification_level,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        """Create User from dictionary."""
        profile_data = data.get('profile', {})
        profile = CitizenProfile.from_dict(profile_data)
        
        return cls(
            email=data.get('email', ''),
            password_hash=data.get('password_hash', ''),
            profile=profile,
            did_id=data.get('did_id'),
            role=data.get('role', UserRole.CITIZEN.value),
            created_at=data.get('created_at', datetime.utcnow()),
            updated_at=data.get('updated_at', datetime.utcnow()),
            is_active=data.get('is_active', True),
            is_verified=data.get('is_verified', False),
            verification_level=data.get('verification_level', 'basic'),
            metadata=data.get('metadata', {})
        )
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password for secure storage."""
        return generate_password_hash(password)
    
    def check_password(self, password: str) -> bool:
        """Check if provided password matches stored hash."""
        return check_password_hash(self.password_hash, password)
    
    def set_password(self, password: str) -> None:
        """Set a new password (hashed)."""
        self.password_hash = self.hash_password(password)
        self.updated_at = datetime.utcnow()
    
    def update_face_hash(self, face_hash: str) -> None:
        """Update the citizen's face hash for biometric verification."""
        self.profile.face_hash = face_hash
        self.updated_at = datetime.utcnow()
    
    def get_public_profile(self) -> Dict[str, Any]:
        """Get public profile data (excluding sensitive information)."""
        profile_dict = self.profile.to_dict()
        # Remove sensitive biometric data from public profile
        profile_dict.pop('face_hash', None)
        
        return {
            'user_id': None,  # Will be set by service
            'email': self.email,
            'profile': profile_dict,
            'did_id': self.did_id,
            'role': self.role,
            'is_verified': self.is_verified,
            'verification_level': self.verification_level,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'metadata': self.metadata
        }


class NationalIDGenerator:
    """
    National ID generation service for Ethiopian citizens.
    
    Generates unique 12-digit national IDs in the format:
    ET + YYYY + 8 random digits
    Example: ET20250012345678
    """
    
    @staticmethod
    def generate_national_id(country_code: str = "ET") -> str:
        """
        Generate a unique national ID.
        
        Args:
            country_code: Country code (default: ET for Ethiopia)
            
        Returns:
            str: 12-digit national ID
        """
        current_year = datetime.now().year
        random_digits = ''.join(random.choices(string.digits, k=8))
        return f"{country_code}{current_year}{random_digits}"
    
    @staticmethod
    def is_valid_national_id(national_id: str) -> bool:
        """
        Validate national ID format.
        
        Args:
            national_id: National ID to validate
            
        Returns:
            bool: True if valid format
        """
        if not national_id or len(national_id) != 12:
            return False
        
        # Check if starts with country code
        if not national_id.startswith(('ET', 'US', 'CA', 'UK')):
            return False
        
        # Check if year portion is valid
        try:
            year_part = national_id[2:6]
            year = int(year_part)
            current_year = datetime.now().year
            if year < 1900 or year > current_year:
                return False
        except ValueError:
            return False
        
        # Check if remaining digits are numeric
        return national_id[6:].isdigit()


class UserService:
    """
    Enhanced service class for citizen user operations in MongoDB.
    
    Provides methods for citizen registration, authentication, and profile management.
    """
    
    def __init__(self):
        """Initialize user service."""
        self.collection_name = 'users'
    
    def create_government_user(self, email: str, password: str, name: str, department: str, role: str = UserRole.GOVERNMENT.value) -> Dict[str, Any]:
        """
        Create a government user account.
        
        Args:
            email: Government user's email
            password: Plain text password
            name: Full name of government user
            department: Government department
            role: User role (government or admin)
            
        Returns:
            Dict containing user information
            
        Raises:
            ValueError: If email already exists or invalid input
        """
        try:
            # Check if user already exists
            if self.get_user_by_email(email):
                raise ValueError(f"User with email {email} already exists")
            
            # Validate input
            if not email or not password or not name:
                raise ValueError("Email, password, and name are required")
            
            if len(password) < 8:
                raise ValueError("Password must be at least 8 characters long")
            
            if role not in [UserRole.GOVERNMENT.value, UserRole.ADMIN.value]:
                raise ValueError("Invalid role for government user")
            
            # Create minimal profile for government users
            profile_data = {
                'first_name': name.split()[0] if name.split() else name,
                'last_name': ' '.join(name.split()[1:]) if len(name.split()) > 1 else '',
                'country': 'ET'
            }
            
            # Generate national ID for government users too
            national_id = self._generate_unique_national_id('ET')
            profile_data['national_id'] = national_id
            
            profile = CitizenProfile.from_dict(profile_data)
            
            # Create government user
            user = User(
                email=email.lower().strip(),
                password_hash=User.hash_password(password),
                profile=profile,
                role=role
            )
            
            # Add government-specific metadata
            user.metadata = {
                'department': department,
                'user_type': 'government_official',
                'registration_source': 'admin_created'
            }
            
            # Insert into MongoDB
            result = mongo.db[self.collection_name].insert_one(user.to_dict())
            user_id = str(result.inserted_id)
            
            current_app.logger.info(f"Created government user {user_id} for department {department}")
            
            # Return user info without password hash
            public_profile = user.get_public_profile()
            public_profile['user_id'] = user_id
            
            return public_profile
            
        except ValueError:
            raise
        except Exception as e:
            current_app.logger.error(f"Failed to create government user: {str(e)}")
            raise ValueError(f"Government user creation failed: {str(e)}")

    def create_citizen(self, email: str, password: str, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new citizen user with comprehensive profile.
        
        Args:
            email: User's email address (must be unique)
            password: Plain text password (will be hashed)
            profile_data: Citizen profile information
            
        Returns:
            Dict containing user information (without password hash)
            
        Raises:
            ValueError: If email already exists or invalid input
        """
        try:
            # Check if user already exists
            if self.get_user_by_email(email):
                raise ValueError(f"User with email {email} already exists")
            
            # Validate input
            if not email or not password:
                raise ValueError("Email and password are required")
            
            if len(password) < 8:
                raise ValueError("Password must be at least 8 characters long")
            
            # Validate required profile fields
            required_fields = ['first_name', 'last_name']
            for field in required_fields:
                if not profile_data.get(field):
                    raise ValueError(f"{field.replace('_', ' ').title()} is required")
            
            # Generate unique national ID
            national_id = self._generate_unique_national_id(profile_data.get('country', 'ET'))
            profile_data['national_id'] = national_id
            
            # Create citizen profile
            profile = CitizenProfile.from_dict(profile_data)
            
            # Create user
            user = User(
                email=email.lower().strip(),
                password_hash=User.hash_password(password),
                profile=profile
            )
            
            # Insert into MongoDB
            result = mongo.db[self.collection_name].insert_one(user.to_dict())
            user_id = str(result.inserted_id)
            
            current_app.logger.info(f"Created citizen {user_id} with national ID {national_id}")
            
            # Return user info without password hash
            public_profile = user.get_public_profile()
            public_profile['user_id'] = user_id
            
            return public_profile
            
        except ValueError:
            raise
        except Exception as e:
            current_app.logger.error(f"Failed to create citizen: {str(e)}")
            raise ValueError(f"Citizen creation failed: {str(e)}")
    
    def _generate_unique_national_id(self, country_code: str) -> str:
        """
        Generate a unique national ID, ensuring no duplicates in database.
        
        Args:
            country_code: Two-letter country code (e.g., 'ET' for Ethiopia)
            
        Returns:
            Unique national ID string
        """
        max_attempts = 100
        for attempt in range(max_attempts):
            national_id = NationalIDGenerator.generate_national_id(country_code)
            
            # Check if this ID already exists
            existing_user = mongo.db[self.collection_name].find_one({
                'profile.national_id': national_id
            })
            
            if not existing_user:
                return national_id
        
        # If we can't generate a unique ID after max_attempts, raise an error
        raise ValueError(f"Unable to generate unique national ID after {max_attempts} attempts")
    
    def register_user(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Register a new user (citizen or government) with comprehensive profile.
        
        Args:
            user_data: User registration data including email, password, role, and profile
            
        Returns:
            Dict containing registration result
        """
        try:
            email = user_data.get('email')
            password = user_data.get('password')
            role = user_data.get('role', 'citizen')
            profile_data = user_data.get('profile', {})
            
            # Validate required fields
            if not email or not password:
                return {
                    'success': False,
                    'message': 'Email and password are required'
                }
            
            # Check if user already exists
            if self.get_user_by_email(email):
                return {
                    'success': False,
                    'message': f'User with email {email} already exists'
                }
            
            # Validate password strength
            if len(password) < 8:
                return {
                    'success': False,
                    'message': 'Password must be at least 8 characters long'
                }
            
            # Handle different user types
            if role == 'citizen':
                # Validate citizen-specific fields
                required_fields = ['first_name', 'last_name']
                for field in required_fields:
                    if not profile_data.get(field):
                        return {
                            'success': False,
                            'message': f'{field.replace("_", " ").title()} is required'
                        }
                
                # Generate unique national ID if not provided
                if not profile_data.get('national_id'):
                    profile_data['national_id'] = self._generate_unique_national_id(
                        profile_data.get('country', 'ET')
                    )
                
                # Create citizen profile
                profile = CitizenProfile.from_dict(profile_data)
                
            elif role in ['government', 'admin']:
                # For government users, create minimal profile
                name = profile_data.get('first_name', '') + ' ' + profile_data.get('last_name', '')
                if not name.strip():
                    return {
                        'success': False,
                        'message': 'Name is required for government users'
                    }
                
                # Generate national ID for government users
                if not profile_data.get('national_id'):
                    profile_data['national_id'] = self._generate_unique_national_id('ET')
                
                profile = CitizenProfile.from_dict(profile_data)
                
            else:
                return {
                    'success': False,
                    'message': f'Invalid user role: {role}'
                }
            
            # Create user object
            user = User(
                email=email.lower().strip(),
                password_hash=User.hash_password(password),
                profile=profile,
                role=role
            )
            
            # Add metadata based on role
            if role in ['government', 'admin']:
                user.metadata = {
                    'department': profile_data.get('department', 'Unknown'),
                    'user_type': 'government_official',
                    'registration_source': 'admin_created'
                }
            else:
                user.metadata = {
                    'user_type': 'citizen',
                    'registration_source': 'self_registration',
                    'signup_method': profile_data.get('signup_method', 'standard')
                }
            
            # Insert into MongoDB
            result = mongo.db[self.collection_name].insert_one(user.to_dict())
            user_id = str(result.inserted_id)
            
            current_app.logger.info(f"Registered {role} user {user_id} with email {email}")
            
            # Return success result
            public_profile = user.get_public_profile()
            public_profile['user_id'] = user_id
            
            return {
                'success': True,
                'message': f'{role.title()} registered successfully',
                'user_id': user_id,
                'user_data': public_profile
            }
            
        except Exception as e:
            current_app.logger.error(f"User registration failed: {str(e)}")
            return {
                'success': False,
                'message': f'Registration failed: {str(e)}'
            }
    
    def update_face_hash(self, user_id: str, face_hash: str) -> bool:
        """
        Update user's face hash for biometric verification.
        
        Args:
            user_id: User's MongoDB ObjectId as string
            face_hash: Computed face hash/embedding
            
        Returns:
            bool: True if update successful
        """
        try:
            from bson import ObjectId
            result = mongo.db[self.collection_name].update_one(
                {'_id': ObjectId(user_id)},
                {
                    '$set': {
                        'profile.face_hash': face_hash,
                        'updated_at': datetime.utcnow()
                    }
                }
            )
            
            if result.modified_count > 0:
                current_app.logger.info(f"Updated face hash for user {user_id}")
                return True
            return False
            
        except Exception as e:
            current_app.logger.error(f"Failed to update face hash for user {user_id}: {str(e)}")
            return False
    
    def get_user_by_national_id(self, national_id: str) -> Optional[Dict[str, Any]]:
        """
        Get user by national ID.
        
        Args:
            national_id: National ID to search for
            
        Returns:
            Dict containing user information or None if not found
        """
        try:
            user_doc = mongo.db[self.collection_name].find_one({
                'profile.national_id': national_id
            })
            if user_doc:
                user_doc['user_id'] = str(user_doc.pop('_id'))
                return user_doc
            return None
        except Exception as e:
            current_app.logger.error(f"Failed to get user by national ID {national_id}: {str(e)}")
            return None
    
    # Keep existing methods with updates for new profile structure
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email address."""
        try:
            user_doc = mongo.db[self.collection_name].find_one({'email': email.lower().strip()})
            if user_doc:
                user_doc['user_id'] = str(user_doc.pop('_id'))
                return user_doc
            return None
        except Exception as e:
            current_app.logger.error(f"Failed to get user by email {email}: {str(e)}")
            return None
    
    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by user ID."""
        try:
            from bson import ObjectId
            user_doc = mongo.db[self.collection_name].find_one({'_id': ObjectId(user_id)})
            if user_doc:
                user_doc['user_id'] = str(user_doc.pop('_id'))
                return user_doc
            return None
        except Exception as e:
            current_app.logger.error(f"Failed to get user by ID {user_id}: {str(e)}")
            return None
    
    def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user with email and password."""
        try:
            user_doc = self.get_user_by_email(email)
            if not user_doc:
                return None
            
            if not user_doc.get('is_active', False):
                return None
            
            # Check password
            if check_password_hash(user_doc['password_hash'], password):
                # Remove password hash from return value
                user_doc.pop('password_hash', None)
                # Remove sensitive biometric data
                if 'profile' in user_doc and 'face_hash' in user_doc['profile']:
                    user_doc['profile'].pop('face_hash', None)
                return user_doc
            
            return None
            
        except Exception as e:
            current_app.logger.error(f"Authentication failed for {email}: {str(e)}")
            return None
    
    def update_user_did(self, user_id: str, did_id: str) -> bool:
        """Update user's DID reference."""
        try:
            from bson import ObjectId
            result = mongo.db[self.collection_name].update_one(
                {'_id': ObjectId(user_id)},
                {
                    '$set': {
                        'did_id': did_id,
                        'updated_at': datetime.utcnow()
                    }
                }
            )
            return result.modified_count > 0
        except Exception as e:
            current_app.logger.error(f"Failed to update DID for user {user_id}: {str(e)}")
            return False
    
    def get_user_stats(self) -> Dict[str, Any]:
        """Get comprehensive user statistics."""
        try:
            total_users = mongo.db[self.collection_name].count_documents({})
            active_users = mongo.db[self.collection_name].count_documents({'is_active': True})
            verified_users = mongo.db[self.collection_name].count_documents({'is_verified': True})
            users_with_dids = mongo.db[self.collection_name].count_documents({'did_id': {'$ne': None}})
            users_with_photos = mongo.db[self.collection_name].count_documents({
                'profile.face_hash': {'$ne': None}
            })
            
            return {
                'total_users': total_users,
                'active_users': active_users,
                'verified_users': verified_users,
                'users_with_dids': users_with_dids,
                'users_with_photos': users_with_photos,
                'verification_pending': total_users - verified_users
            }
        except Exception as e:
            current_app.logger.error(f"Failed to get user statistics: {str(e)}")
            return {'error': str(e)} 
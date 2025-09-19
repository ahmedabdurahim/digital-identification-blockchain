"""
Base Blockchain Provider: Abstract interface for all blockchain providers.

This module defines the common interface that all blockchain providers must implement.
Currently supports mock and Indy providers, but can be extended for other blockchains.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from flask import Flask


class BlockchainProvider(ABC):
    """
    Abstract base class for blockchain providers.
    
    All blockchain providers (mock, Indy, etc.) must implement these methods.
    This ensures a consistent interface regardless of the underlying blockchain technology.
    """
    
    def __init__(self, app: Flask):
        """
        Initialize the blockchain provider with Flask app configuration.
        
        Args:
            app: Flask application instance with configuration
        """
        self.app = app
        self.config = app.config
    
    @abstractmethod
    def create_did(self, owner_id: str, metadata: Dict[str, Any]) -> str:
        """
        Create a new Decentralized Identifier (DID).
        
        Args:
            owner_id: Internal user ID who will own this DID
            metadata: Additional metadata for the DID (e.g., public key info)
            
        Returns:
            str: The created DID string (e.g., "did:indy:sovrin:123...")
            
        Raises:
            BlockchainError: If DID creation fails
        """
        pass
    
    @abstractmethod
    def anchor_did(self, did: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Anchor a DID to the blockchain (make it publicly resolvable).
        
        Args:
            did: The DID to anchor
            metadata: DID document and metadata to store on blockchain
            
        Returns:
            Dict containing transaction details and blockchain response
            
        Raises:
            BlockchainError: If anchoring fails
        """
        pass
    
    @abstractmethod
    def get_did(self, did: str) -> Dict[str, Any]:
        """
        Retrieve DID document from blockchain.
        
        Args:
            did: The DID to look up
            
        Returns:
            Dict containing DID document and metadata
            
        Raises:
            BlockchainError: If DID not found or retrieval fails
        """
        pass
    
    @abstractmethod
    def issue_credential(self, issuer_did: str, subject_did: str, claims: Dict[str, Any]) -> Dict[str, Any]:
        """
        Issue a verifiable credential.
        
        Args:
            issuer_did: DID of the credential issuer
            subject_did: DID of the credential subject
            claims: Claims/attributes to include in the credential
            
        Returns:
            Dict containing the issued credential and proof
            
        Raises:
            BlockchainError: If credential issuance fails
        """
        pass
    
    @abstractmethod
    def revoke_credential(self, credential_id: str, reason: Optional[str] = None) -> bool:
        """
        Revoke a previously issued credential.
        
        Args:
            credential_id: Unique identifier of the credential to revoke
            reason: Optional reason for revocation
            
        Returns:
            bool: True if revocation was successful
            
        Raises:
            BlockchainError: If revocation fails
        """
        pass
    
    @abstractmethod
    def verify_credential(self, presentation: Dict[str, Any]) -> Dict[str, Any]:
        """
        Verify a credential presentation.
        
        Args:
            presentation: The credential presentation to verify
            
        Returns:
            Dict containing verification results and details
            
        Raises:
            BlockchainError: If verification fails
        """
        pass
    
    @abstractmethod
    def check_revocation_status(self, credential_id: str) -> bool:
        """
        Check if a credential has been revoked.
        
        Args:
            credential_id: Unique identifier of the credential
            
        Returns:
            bool: True if credential is revoked, False if still valid
            
        Raises:
            BlockchainError: If status check fails
        """
        pass


class BlockchainError(Exception):
    """
    Custom exception for blockchain-related errors.
    
    This exception should be raised by all blockchain providers
    when operations fail, providing consistent error handling.
    """
    
    def __init__(self, message: str, code: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        """
        Initialize blockchain error.
        
        Args:
            message: Human-readable error message
            code: Optional error code for programmatic handling
            details: Optional additional error details
        """
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for JSON responses."""
        return {
            'error': self.message,
            'code': self.code,
            'details': self.details
        }

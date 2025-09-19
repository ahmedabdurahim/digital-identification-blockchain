"""
Simplified Blockchain Initialization Service using ACA-Py HTTP API
================================================================

This service replaces the complex blockchain_init.py with a clean implementation
that communicates with ACA-Py via HTTP API calls instead of direct Python imports.

Features:
- Docker container management for von-network Indy ledger
- ACA-Py service health checking and initialization
- Government DID and schema setup via HTTP API
- Clean separation between Flask and ACA-Py services

No direct aries-cloudagent imports required!
"""

import asyncio
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, Any, Optional

import docker
import requests
from flask import current_app

from app.services.aca_py_service import get_aca_service, ACAConnectionError, ACAOperationError

# Configure logging
logger = logging.getLogger(__name__)

# Configuration
LEDGER_CONFIG = {
    'genesis_url': 'http://localhost:9000/genesis',
    'ledger_url': 'http://localhost:9000',
    'docker_compose_file': 'docker-compose.yml',
    'network_timeout': 30,
    'container_startup_timeout': 120
}

# Ethiopian Digital ID Schema Configuration
ETHIOPIAN_SCHEMA = {
    'name': 'Ethiopian-Digital-ID',
    'version': '1.0',
    'attributes': [
        'first_name', 'middle_name', 'last_name',
        'national_id', 'date_of_birth', 'nationality',
        'email', 'face_hash', 'issued_date', 'issuer_did'
    ]
}


class BlockchainInitializationError(Exception):
    """Custom exception for blockchain initialization errors."""
    pass


class EthiopianBlockchainClient:
    """
    Simplified Ethiopian Digital ID Blockchain Client using ACA-Py HTTP API.
    
    This client manages blockchain operations for the Ethiopian National Digital ID system
    by communicating with ACA-Py via clean HTTP API calls.
    """
    
    def __init__(self):
        self.aca_service = get_aca_service()
        self.initialized = False
        self.public_did = None
        self.schema_id = None
        self.cred_def_id = None
        
    async def initialize(self) -> bool:
        """Initialize the blockchain client by setting up ACA-Py integration."""
        try:
            logger.info("🇪🇹 Initializing Ethiopian Blockchain Client with ACA-Py...")
            
            # Check ACA-Py health
            if not await self._wait_for_aca_py():
                raise BlockchainInitializationError("ACA-Py service not available")
            
            # Set up government issuer DID
            await self._setup_government_issuer()
            
            # Set up credential infrastructure
            await self._setup_credential_infrastructure()
            
            self.initialized = True
            logger.info("✅ Ethiopian Blockchain Client initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize blockchain client: {e}")
            return False
    
    async def _wait_for_aca_py(self, timeout: int = 60) -> bool:
        """Wait for ACA-Py service to become available."""
        logger.info("⏳ Waiting for ACA-Py service...")
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                health = self.aca_service.health_check()
                if health.get('healthy'):
                    logger.info("✅ ACA-Py service is healthy")
                    return True
                else:
                    logger.debug(f"ACA-Py health check failed: {health.get('error')}")
            except Exception as e:
                logger.debug(f"ACA-Py health check error: {e}")
            
            time.sleep(2)
        
        logger.error("❌ ACA-Py service not available after timeout")
        return False
    
    async def _setup_government_issuer(self):
        """Set up government issuer DID."""
        try:
            # Check if public DID already exists
            public_did_result = self.aca_service.get_public_did()
            
            if public_did_result.get('success') and public_did_result.get('did'):
                self.public_did = public_did_result['did']
                logger.info(f"🏛️ Using existing public DID: {self.public_did}")
                return
            
            # Create new DID with seed for consistent government identity
            did_result = self.aca_service.create_did(
                method="sov",
                seed="000000000000000000Ethiopian01"  # Government seed
            )
            
            if not did_result.get('success'):
                raise BlockchainInitializationError(f"Failed to create DID: {did_result.get('error')}")
            
            self.public_did = did_result['did']
            
            # Set as public DID
            public_result = self.aca_service.set_public_did(self.public_did)
            if not public_result.get('success'):
                logger.warning(f"Could not set public DID: {public_result.get('error')}")
            
            logger.info(f"🆔 Government Issuer DID: {self.public_did}")
            
        except Exception as e:
            logger.error(f"❌ Failed to setup government issuer: {e}")
            raise
    
    async def _setup_credential_infrastructure(self):
        """Set up credential schema and definition for Ethiopian Digital ID."""
        try:
            # Create schema
            schema_result = self.aca_service.create_schema(
                schema_name=ETHIOPIAN_SCHEMA['name'],
                schema_version=ETHIOPIAN_SCHEMA['version'],
                attributes=ETHIOPIAN_SCHEMA['attributes']
            )
            
            if not schema_result.get('success'):
                raise BlockchainInitializationError(f"Failed to create schema: {schema_result.get('error')}")
            
            self.schema_id = schema_result['schema_id']
            logger.info(f"📋 Schema created: {self.schema_id}")
            
            # Create credential definition
            cred_def_result = self.aca_service.create_credential_definition(
                schema_id=self.schema_id,
                tag="Ethiopian-Digital-ID-Cred-Def"
            )
            
            if not cred_def_result.get('success'):
                raise BlockchainInitializationError(f"Failed to create credential definition: {cred_def_result.get('error')}")
            
            self.cred_def_id = cred_def_result['credential_definition_id']
            logger.info(f"📜 Credential definition created: {self.cred_def_id}")
            
        except Exception as e:
            logger.error(f"❌ Failed to setup credential infrastructure: {e}")
            raise
    
    async def create_citizen_did(self, citizen_data: Dict[str, Any]) -> Dict[str, str]:
        """
        Create a new DID for a citizen via ACA-Py.
        
        Args:
            citizen_data: Citizen information dictionary
            
        Returns:
            Dict with did and verkey
        """
        try:
            if not self.initialized:
                raise BlockchainInitializationError("Blockchain client not initialized")
            
            # Create citizen DID via ACA-Py
            did_result = self.aca_service.create_did(method="sov")
            
            if not did_result.get('success'):
                raise Exception(f"Failed to create citizen DID: {did_result.get('error')}")
            
            citizen_did = did_result['did']
            citizen_verkey = did_result['verkey']
            
            logger.info(f"🆔 Created citizen DID: {citizen_did}")
            return {'did': citizen_did, 'verkey': citizen_verkey}
            
        except Exception as e:
            logger.error(f"❌ Failed to create citizen DID: {e}")
            raise
    
    async def issue_digital_id_credential(self, citizen_data: Dict[str, Any], 
                                         connection_id: str = None) -> Dict[str, Any]:
        """
        Issue an Ethiopian Digital ID credential via ACA-Py.
        
        Args:
            citizen_data: Complete citizen information
            connection_id: Optional connection ID for direct issuance
            
        Returns:
            Credential issuance result
        """
        try:
            if not self.initialized:
                raise BlockchainInitializationError("Blockchain client not initialized")
            
            # Prepare credential attributes
            from datetime import datetime
            attributes = {
                'first_name': citizen_data.get('first_name', ''),
                'middle_name': citizen_data.get('middle_name', ''),
                'last_name': citizen_data.get('last_name', ''),
                'national_id': citizen_data.get('national_id', ''),
                'date_of_birth': citizen_data.get('date_of_birth', ''),
                'nationality': citizen_data.get('nationality', 'Ethiopian'),
                'email': citizen_data.get('email', ''),
                'face_hash': citizen_data.get('face_hash', ''),
                'issued_date': datetime.utcnow().isoformat(),
                'issuer_did': self.public_did
            }
            
            if connection_id:
                # Issue credential via connection
                credential_result = self.aca_service.issue_credential(
                    connection_id=connection_id,
                    credential_definition_id=self.cred_def_id,
                    attributes=attributes,
                    comment="Ethiopian National Digital ID Credential"
                )
                
                if not credential_result.get('success'):
                    raise Exception(f"Failed to issue credential: {credential_result.get('error')}")
                
                logger.info(f"🎫 Issued Ethiopian Digital ID credential: {credential_result['credential_exchange_id']}")
                
                return {
                    'credential_id': credential_result['credential_exchange_id'],
                    'connection_id': connection_id,
                    'schema_id': self.schema_id,
                    'cred_def_id': self.cred_def_id,
                    'attributes': attributes,
                    'issued_at': datetime.utcnow().isoformat()
                }
            else:
                # For now, create a placeholder credential record
                # In production, this would involve proper connection establishment
                credential_id = f"eth-digital-id-{citizen_data.get('national_id', 'unknown')}"
                
                logger.info(f"🎫 Created Ethiopian Digital ID credential: {credential_id}")
                
                return {
                    'credential_id': credential_id,
                    'schema_id': self.schema_id,
                    'cred_def_id': self.cred_def_id,
                    'attributes': attributes,
                    'issued_at': datetime.utcnow().isoformat()
                }
            
        except Exception as e:
            logger.error(f"❌ Failed to issue credential: {e}")
            raise
    
    async def verify_credential(self, presentation_exchange_id: str) -> Dict[str, Any]:
        """
        Verify a credential presentation via ACA-Py.
        
        Args:
            presentation_exchange_id: The presentation exchange ID to verify
            
        Returns:
            Verification result
        """
        try:
            if not self.initialized:
                raise BlockchainInitializationError("Blockchain client not initialized")
            
            verification_result = self.aca_service.verify_presentation(presentation_exchange_id)
            
            return {
                'verified': verification_result.get('verified', False),
                'presentation_exchange_id': presentation_exchange_id,
                'issuer_did': self.public_did,
                'schema_id': self.schema_id,
                'status': 'valid' if verification_result.get('verified') else 'invalid'
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to verify credential: {e}")
            return {'verified': False, 'error': str(e)}
    
    def get_status(self) -> Dict[str, Any]:
        """Get the current status of the blockchain client."""
        aca_health = self.aca_service.health_check()
        
        return {
            'initialized': self.initialized,
            'aca_py_healthy': aca_health.get('healthy', False),
            'aca_py_admin_url': self.aca_service.admin_url,
            'public_did': self.public_did,
            'schema_id': self.schema_id,
            'cred_def_id': self.cred_def_id,
            'schema_name': ETHIOPIAN_SCHEMA['name'],
            'schema_version': ETHIOPIAN_SCHEMA['version']
        }


class DockerManager:
    """Manages Docker containers for the von-network Indy ledger."""
    
    def __init__(self):
        self.client = None
        
    def check_docker_available(self) -> bool:
        """Check if Docker is installed and running."""
        try:
            self.client = docker.from_env()
            self.client.ping()
            logger.info("🐳 Docker is available and running")
            return True
        except Exception as e:
            logger.error(f"❌ Docker not available: {e}")
            return False
    
    def is_ledger_running(self) -> bool:
        """Check if the von-network containers are running."""
        try:
            if not self.client:
                return False
                
            # Check for von-network containers
            containers = self.client.containers.list()
            von_containers = [c for c in containers if 'von-network' in str(c.image.tags)]
            
            if len(von_containers) >= 4:  # Should have 4 nodes + webserver
                logger.info(f"🌐 Found {len(von_containers)} von-network containers running")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Error checking ledger status: {e}")
            return False
    
    def start_ledger(self) -> bool:
        """Start the von-network Indy ledger using docker-compose."""
        try:
            logger.info("🚀 Starting von-network Indy ledger and ACA-Py...")
            
            # Use docker-compose to start all services
            result = subprocess.run(
                ['docker-compose', 'up', '-d'],
                cwd=Path.cwd(),
                capture_output=True,
                text=True,
                timeout=LEDGER_CONFIG['container_startup_timeout']
            )
            
            if result.returncode == 0:
                logger.info("✅ Docker services started successfully")
                
                # Wait for services to be ready
                self._wait_for_ledger_ready()
                return True
            else:
                logger.error(f"❌ Failed to start Docker services: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("❌ Timeout starting Docker containers")
            return False
        except Exception as e:
            logger.error(f"❌ Error starting ledger: {e}")
            return False
    
    def _wait_for_ledger_ready(self):
        """Wait for the ledger to be ready to accept connections."""
        logger.info("⏳ Waiting for ledger to be ready...")
        
        for attempt in range(LEDGER_CONFIG['network_timeout']):
            try:
                response = requests.get(
                    LEDGER_CONFIG['ledger_url'] + '/status',
                    timeout=2
                )
                if response.status_code == 200:
                    logger.info("✅ Ledger is ready")
                    return True
            except:
                pass
            
            time.sleep(1)
        
        logger.warning("⚠️ Ledger readiness check timed out")
        return False


def check_docker_and_start_ledger() -> bool:
    """Check Docker availability and start the ledger if needed."""
    docker_mgr = DockerManager()
    
    # Check if Docker is available
    if not docker_mgr.check_docker_available():
        logger.error("❌ Docker is required but not available")
        return False
    
    # Check if ledger is already running
    if docker_mgr.is_ledger_running():
        logger.info("✅ von-network ledger is already running")
        return True
    
    # Start the ledger and ACA-Py
    return docker_mgr.start_ledger()


async def initialize_blockchain() -> EthiopianBlockchainClient:
    """
    Complete blockchain initialization process using ACA-Py HTTP API.
    
    Returns:
        Initialized EthiopianBlockchainClient instance
    """
    logger.info("🇪🇹 Starting Ethiopian Digital ID blockchain initialization...")
    
    try:
        # Step 1: Check and start Docker/ledger
        if not check_docker_and_start_ledger():
            raise BlockchainInitializationError("Failed to start Docker/ledger")
        
        # Step 2: Initialize blockchain client with ACA-Py
        client = EthiopianBlockchainClient()
        if not await client.initialize():
            raise BlockchainInitializationError("Failed to initialize blockchain client")
        
        logger.info("🎉 Ethiopian Digital ID blockchain ready via ACA-Py!")
        return client
        
    except Exception as e:
        logger.error(f"❌ Blockchain initialization failed: {e}")
        raise


def get_blockchain_status() -> Dict[str, Any]:
    """Get comprehensive blockchain system status."""
    docker_mgr = DockerManager()
    aca_service = get_aca_service()
    
    status = {
        'docker_available': docker_mgr.check_docker_available(),
        'ledger_running': docker_mgr.is_ledger_running(),
        'ledger_url': LEDGER_CONFIG['ledger_url'],
        'aca_py_status': aca_service.health_check()
    }
    
    # Check ledger HTTP endpoint
    try:
        response = requests.get(LEDGER_CONFIG['ledger_url'] + '/status', timeout=5)
        status['ledger_accessible'] = response.status_code == 200
    except:
        status['ledger_accessible'] = False
    
    return status


# Global blockchain client instance
_blockchain_client = None


async def get_blockchain_client() -> EthiopianBlockchainClient:
    """Get the global blockchain client instance, initializing if needed."""
    global _blockchain_client
    
    if not _blockchain_client:
        _blockchain_client = await initialize_blockchain()
    
    return _blockchain_client


# Async wrapper for Flask integration
def run_async(coro):
    """Run an async coroutine in a new event loop (for Flask integration)."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(coro) 
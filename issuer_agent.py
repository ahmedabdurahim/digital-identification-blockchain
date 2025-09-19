#!/usr/bin/env python3
"""
Ethiopian Digital ID Portal - Issuer Agent
==========================================

This agent acts as the government credential issuer for the Ethiopian National Digital ID system.
It creates DIDs, registers schemas and credential definitions on the Indy ledger,
and issues verifiable credentials to citizens.

Features:
- Creates public DID on Indy ledger
- Registers citizen credential schema
- Issues verifiable credentials
- Flask API for integration with main portal

Usage:
    python issuer_agent.py

Endpoints:
    GET  /status       - Agent status and configuration
    POST /create-did   - Create and register public DID
    POST /setup-schema - Register credential schema
    POST /invite       - Create connection invitation
    POST /issue        - Issue credential to holder
    GET  /connections  - List active connections
"""

import asyncio
import json
import logging
import os
import sys
import uuid
from datetime import datetime
from typing import Dict, Any, Optional

import aiohttp
import requests
from flask import Flask, request, jsonify
from aries_cloudagent.core.plugin_registry import PluginRegistry
from aries_cloudagent.config import argparse as arg
from aries_cloudagent.config.default_context import DefaultContextBuilder
from aries_cloudagent.config.injector import Injector
from aries_cloudagent.admin.server import AdminServer
from aries_cloudagent.protocols.connections.v1_0.manager import ConnectionManager
from aries_cloudagent.protocols.issue_credential.v1_0.manager import CredentialManager
from aries_cloudagent.ledger.base import BaseLedger
from aries_cloudagent.storage.base import BaseStorage
from indy import ledger, wallet, did, anoncreds

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Flask app for HTTP API
app = Flask(__name__)

# Global agent state
agent_context = None
agent_config = {
    'agent_name': 'Ethiopian-Government-Issuer',
    'admin_port': 8021,
    'inbound_port': 8020,
    'genesis_url': 'http://localhost:9000/genesis',
    'seed': '000000000000000000000000Issuer01',  # Fixed seed for consistent DID
    'wallet_name': 'issuer_wallet',
    'wallet_key': 'issuer_wallet_key_123',
    'auto_accept_invites': True,
    'auto_accept_requests': True,
    'auto_ping_connection': True,
    'auto_respond_messages': True
}

# Credential schema and definition IDs (set after creation)
schema_info = {
    'schema_id': None,
    'cred_def_id': None,
    'schema_name': 'Ethiopian-Citizen-ID',
    'schema_version': '1.0',
    'schema_attributes': [
        'first_name',
        'middle_name', 
        'last_name',
        'national_id',
        'date_of_birth',
        'nationality',
        'email',
        'face_hash',
        'issued_date',
        'issuer_did'
    ]
}

# Connection tracking
active_connections = {}


class AriesIssuerAgent:
    """Hyperledger Aries issuer agent for Ethiopian Digital ID credentials."""
    
    def __init__(self):
        self.context = None
        self.admin_server = None
        self.public_did = None
        self.wallet_handle = None
        
    async def initialize(self):
        """Initialize the Aries agent with Indy ledger connection."""
        logger.info("🇪🇹 Initializing Ethiopian Government Issuer Agent...")
        
        try:
            # Create agent context
            builder = DefaultContextBuilder()
            
            # Configure agent settings
            settings = {
                'admin.admin_api_key': 'ethiopian_gov_admin_key',
                'admin.admin_insecure_mode': True,
                'debug.auto_accept_invites': True,
                'debug.auto_accept_requests': True,
                'debug.auto_ping_connection': True,
                'debug.auto_respond_messages': True,
                'ledger.genesis_url': agent_config['genesis_url'],
                'wallet.name': agent_config['wallet_name'],
                'wallet.key': agent_config['wallet_key'],
                'wallet.type': 'indy',
                'transport.inbound_configs': [[
                    'http',
                    '0.0.0.0',
                    str(agent_config['inbound_port'])
                ]],
                'transport.outbound_configs': [['http']],
                'admin.enabled': True,
                'admin.host': '0.0.0.0',
                'admin.port': str(agent_config['admin_port'])
            }
            
            # Build context
            builder.update_settings(settings)
            self.context = await builder.build()
            
            # Create wallet and DID if not exists
            await self._setup_wallet_and_did()
            
            logger.info(f"✅ Issuer agent initialized with DID: {self.public_did}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize issuer agent: {e}")
            return False
    
    async def _setup_wallet_and_did(self):
        """Create wallet and public DID for the issuer."""
        try:
            # Create or open wallet
            wallet_config = json.dumps({
                'id': agent_config['wallet_name'],
                'storage_type': 'default'
            })
            wallet_credentials = json.dumps({
                'key': agent_config['wallet_key']
            })
            
            try:
                await wallet.create_wallet(wallet_config, wallet_credentials)
                logger.info("📁 Created new issuer wallet")
            except Exception:
                logger.info("📁 Wallet already exists, opening...")
            
            self.wallet_handle = await wallet.open_wallet(wallet_config, wallet_credentials)
            
            # Create DID with seed for consistent issuer identity
            did_info = json.dumps({'seed': agent_config['seed']})
            self.public_did, verkey = await did.create_and_store_my_did(
                self.wallet_handle, did_info
            )
            
            # Register DID on ledger (if not already registered)
            await self._register_did_on_ledger()
            
            logger.info(f"🆔 Issuer DID: {self.public_did}")
            logger.info(f"🔑 Verkey: {verkey}")
            
        except Exception as e:
            logger.error(f"❌ Failed to setup wallet/DID: {e}")
            raise
    
    async def _register_did_on_ledger(self):
        """Register the public DID on the Indy ledger."""
        try:
            # Get ledger from context
            ledger_instance: BaseLedger = await self.context.inject(BaseLedger)
            
            # Check if DID is already on ledger
            try:
                get_nym_request = await ledger.build_get_nym_request(
                    self.public_did, self.public_did
                )
                
                response = await ledger_instance.submit_request(get_nym_request)
                
                if response and json.loads(response)['result']['data']:
                    logger.info("🏛️ DID already registered on ledger")
                    return
                    
            except Exception:
                pass  # DID not found, proceed with registration
            
            # Register new DID (simplified for development - in production this requires endorser)
            logger.info("🏛️ Registering DID on ledger...")
            
            # For von-network development, we can auto-register
            # In production, this would require proper endorser flow
            nym_request = await ledger.build_nym_request(
                self.public_did,
                self.public_did,
                None,  # verkey will be derived
                None,  # alias
                'ENDORSER'  # role
            )
            
            await ledger_instance.submit_request(nym_request, sign=True, sign_did=self.public_did)
            logger.info("✅ DID registered on ledger")
            
        except Exception as e:
            logger.warning(f"⚠️ Could not register DID on ledger: {e}")
            # Continue anyway for development
    
    async def create_schema(self) -> str:
        """Create and register citizen credential schema on ledger."""
        try:
            if schema_info['schema_id']:
                logger.info(f"📋 Schema already exists: {schema_info['schema_id']}")
                return schema_info['schema_id']
            
            logger.info("📋 Creating Ethiopian Citizen ID schema...")
            
            # Create schema
            schema_id, schema_json = await anoncreds.issuer_create_schema(
                self.public_did,
                schema_info['schema_name'],
                schema_info['schema_version'],
                json.dumps(schema_info['schema_attributes'])
            )
            
            # Submit to ledger
            ledger_instance: BaseLedger = await self.context.inject(BaseLedger)
            
            schema_request = await ledger.build_schema_request(
                self.public_did, schema_json
            )
            
            await ledger_instance.submit_request(schema_request, sign=True, sign_did=self.public_did)
            
            schema_info['schema_id'] = schema_id
            logger.info(f"✅ Schema created: {schema_id}")
            
            return schema_id
            
        except Exception as e:
            logger.error(f"❌ Failed to create schema: {e}")
            raise
    
    async def create_credential_definition(self, schema_id: str) -> str:
        """Create credential definition for the schema."""
        try:
            if schema_info['cred_def_id']:
                logger.info(f"📜 Cred def already exists: {schema_info['cred_def_id']}")
                return schema_info['cred_def_id']
            
            logger.info("📜 Creating credential definition...")
            
            # Get schema from ledger
            ledger_instance: BaseLedger = await self.context.inject(BaseLedger)
            
            get_schema_request = await ledger.build_get_schema_request(
                self.public_did, schema_id
            )
            schema_response = await ledger_instance.submit_request(get_schema_request)
            
            # Create credential definition
            cred_def_id, cred_def_json = await anoncreds.issuer_create_and_store_credential_def(
                self.wallet_handle,
                self.public_did,
                schema_response,
                'Ethiopian-Citizen-ID-Cred-Def',
                'CL',  # Camenisch-Lysyanskaya signatures
                json.dumps({'support_revocation': False})
            )
            
            # Submit to ledger
            cred_def_request = await ledger.build_cred_def_request(
                self.public_did, cred_def_json
            )
            
            await ledger_instance.submit_request(cred_def_request, sign=True, sign_did=self.public_did)
            
            schema_info['cred_def_id'] = cred_def_id
            logger.info(f"✅ Credential definition created: {cred_def_id}")
            
            return cred_def_id
            
        except Exception as e:
            logger.error(f"❌ Failed to create credential definition: {e}")
            raise


# Global agent instance
issuer_agent = AriesIssuerAgent()


# Flask API Routes
@app.route('/status', methods=['GET'])
def get_status():
    """Get agent status and configuration."""
    return jsonify({
        'agent_name': agent_config['agent_name'],
        'status': 'running' if issuer_agent.context else 'not_initialized',
        'public_did': issuer_agent.public_did,
        'schema_id': schema_info['schema_id'],
        'cred_def_id': schema_info['cred_def_id'],
        'admin_port': agent_config['admin_port'],
        'inbound_port': agent_config['inbound_port'],
        'connections_count': len(active_connections),
        'genesis_url': agent_config['genesis_url']
    })


@app.route('/create-did', methods=['POST'])
def create_did():
    """Create and register public DID (already done in initialization)."""
    if not issuer_agent.public_did:
        return jsonify({'error': 'Agent not initialized'}), 500
    
    return jsonify({
        'status': 'success',
        'public_did': issuer_agent.public_did,
        'message': 'Ethiopian Government Issuer DID ready'
    })


@app.route('/setup-schema', methods=['POST'])
async def setup_schema():
    """Register schema and credential definition."""
    try:
        if not issuer_agent.context:
            return jsonify({'error': 'Agent not initialized'}), 500
        
        # Create schema
        schema_id = await issuer_agent.create_schema()
        
        # Create credential definition
        cred_def_id = await issuer_agent.create_credential_definition(schema_id)
        
        return jsonify({
            'status': 'success',
            'schema_id': schema_id,
            'cred_def_id': cred_def_id,
            'schema_attributes': schema_info['schema_attributes'],
            'message': 'Ethiopian Citizen ID credential schema ready'
        })
        
    except Exception as e:
        logger.error(f"Setup schema error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/invite', methods=['POST'])
async def create_invitation():
    """Create connection invitation for holder agents."""
    try:
        if not issuer_agent.context:
            return jsonify({'error': 'Agent not initialized'}), 500
        
        # Create connection invitation
        connection_mgr = ConnectionManager(issuer_agent.context)
        
        # Generate invitation
        (connection_record, invitation) = await connection_mgr.create_invitation(
            auto_accept=True,
            public=False,
            alias="Ethiopian-Government-Issuer"
        )
        
        # Store connection
        connection_id = connection_record.connection_id
        active_connections[connection_id] = {
            'id': connection_id,
            'state': connection_record.state,
            'created_at': datetime.now().isoformat(),
            'alias': 'Pending-Citizen'
        }
        
        # Create invitation URL
        invitation_url = f"http://localhost:{agent_config['admin_port']}/invitation?c_i={invitation.to_url()}"
        
        logger.info(f"📨 Created invitation: {connection_id}")
        
        return jsonify({
            'status': 'success',
            'connection_id': connection_id,
            'invitation': invitation.serialize(),
            'invitation_url': invitation_url,
            'message': 'Connection invitation ready for Ethiopian citizen'
        })
        
    except Exception as e:
        logger.error(f"Create invitation error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/issue', methods=['POST'])
async def issue_credential():
    """Issue Ethiopian citizen credential to connected holder."""
    try:
        data = request.get_json()
        
        if not issuer_agent.context:
            return jsonify({'error': 'Agent not initialized'}), 500
        
        if not schema_info['cred_def_id']:
            return jsonify({'error': 'Schema not set up. Call /setup-schema first'}), 400
        
        # Get connection ID
        connection_id = data.get('connection_id')
        if not connection_id or connection_id not in active_connections:
            return jsonify({'error': 'Invalid or missing connection_id'}), 400
        
        # Get citizen data
        citizen_data = data.get('citizen_data', {})
        
        # Prepare credential attributes
        credential_attributes = [
            {'name': 'first_name', 'value': citizen_data.get('first_name', '')},
            {'name': 'middle_name', 'value': citizen_data.get('middle_name', '')},
            {'name': 'last_name', 'value': citizen_data.get('last_name', '')},
            {'name': 'national_id', 'value': citizen_data.get('national_id', '')},
            {'name': 'date_of_birth', 'value': citizen_data.get('date_of_birth', '')},
            {'name': 'nationality', 'value': citizen_data.get('nationality', 'Ethiopian')},
            {'name': 'email', 'value': citizen_data.get('email', '')},
            {'name': 'face_hash', 'value': citizen_data.get('face_hash', '')},
            {'name': 'issued_date', 'value': datetime.now().isoformat()},
            {'name': 'issuer_did', 'value': issuer_agent.public_did}
        ]
        
        # Issue credential
        credential_mgr = CredentialManager(issuer_agent.context)
        
        credential_exchange = await credential_mgr.create_offer(
            cred_def_id=schema_info['cred_def_id'],
            connection_id=connection_id,
            credential_preview=credential_attributes,
            auto_issue=True,
            auto_remove=False,
            comment="Ethiopian National Digital ID Credential"
        )
        
        credential_id = credential_exchange.credential_exchange_id
        
        logger.info(f"🎫 Issued credential {credential_id} to citizen {citizen_data.get('national_id')}")
        
        return jsonify({
            'status': 'success',
            'credential_exchange_id': credential_id,
            'connection_id': connection_id,
            'credential_attributes': credential_attributes,
            'message': f'Ethiopian Digital ID credential issued to {citizen_data.get("first_name", "citizen")}'
        })
        
    except Exception as e:
        logger.error(f"Issue credential error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/connections', methods=['GET'])
def get_connections():
    """List active connections."""
    return jsonify({
        'connections': list(active_connections.values()),
        'count': len(active_connections)
    })


async def initialize_agent():
    """Initialize the Aries issuer agent."""
    success = await issuer_agent.initialize()
    if not success:
        logger.error("❌ Failed to initialize agent")
        sys.exit(1)
    
    # Auto-setup schema on startup
    try:
        await issuer_agent.create_schema()
        await issuer_agent.create_credential_definition(schema_info['schema_id'])
        logger.info("🏗️ Schema and credential definition ready")
    except Exception as e:
        logger.warning(f"⚠️ Could not auto-setup schema: {e}")


def run_flask_app():
    """Run the Flask HTTP API server."""
    logger.info(f"🌐 Starting issuer API server on port {agent_config['admin_port'] + 100}")
    app.run(
        host='0.0.0.0',
        port=agent_config['admin_port'] + 100,  # 8121
        debug=False,
        threaded=True
    )


async def main():
    """Main entry point for the issuer agent."""
    print("🇪🇹" * 20)
    print("ETHIOPIAN GOVERNMENT CREDENTIAL ISSUER AGENT")
    print("🇪🇹" * 20)
    print()
    
    # Initialize agent
    await initialize_agent()
    
    print(f"✅ Issuer Agent Running:")
    print(f"   🆔 DID: {issuer_agent.public_did}")
    print(f"   📋 Schema: {schema_info['schema_id']}")
    print(f"   📜 Cred Def: {schema_info['cred_def_id']}")
    print(f"   🌐 API: http://localhost:{agent_config['admin_port'] + 100}")
    print(f"   🔧 Admin: http://localhost:{agent_config['admin_port']}")
    print()
    print("Ready to issue Ethiopian Digital ID credentials! 🎫")
    print()
    
    # Run Flask app in background
    import threading
    flask_thread = threading.Thread(target=run_flask_app, daemon=True)
    flask_thread.start()
    
    # Keep agent running
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("🛑 Shutting down issuer agent...")


if __name__ == '__main__':
    asyncio.run(main()) 
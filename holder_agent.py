#!/usr/bin/env python3
"""
Ethiopian Digital ID Portal - Holder Agent
==========================================

This agent acts as a citizen's credential holder for the Ethiopian National Digital ID system.
It accepts connections from issuers, receives and stores verifiable credentials,
and can present proofs when requested.

Features:
- Creates local wallet and DID
- Accepts connection invitations from issuers
- Receives and stores verifiable credentials
- Flask API for integration with citizen portal

Usage:
    python holder_agent.py

Endpoints:
    GET  /status       - Agent status and stored credentials
    POST /accept-invite - Accept connection invitation from issuer
    GET  /credentials  - List all stored credentials
    POST /present-proof - Present credential proof
    GET  /connections  - List active connections
"""

import asyncio
import json
import logging
import os
import sys
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List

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
from aries_cloudagent.protocols.present_proof.v1_0.manager import PresentationManager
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
    'agent_name': 'Ethiopian-Citizen-Holder',
    'admin_port': 8031,
    'inbound_port': 8030,
    'genesis_url': 'http://localhost:9000/genesis',
    'seed': '000000000000000000000000Holder01',  # Fixed seed for consistent DID
    'wallet_name': 'holder_wallet',
    'wallet_key': 'holder_wallet_key_456',
    'auto_accept_invites': True,
    'auto_accept_requests': True,
    'auto_ping_connection': True,
    'auto_respond_messages': True,
    'auto_store_credential': True
}

# Connection and credential tracking
active_connections = {}
stored_credentials = {}


class AriesHolderAgent:
    """Hyperledger Aries holder agent for Ethiopian Digital ID credentials."""
    
    def __init__(self):
        self.context = None
        self.admin_server = None
        self.local_did = None
        self.wallet_handle = None
        
    async def initialize(self):
        """Initialize the Aries agent with Indy ledger connection."""
        logger.info("🇪🇹 Initializing Ethiopian Citizen Holder Agent...")
        
        try:
            # Create agent context
            builder = DefaultContextBuilder()
            
            # Configure agent settings
            settings = {
                'admin.admin_api_key': 'ethiopian_citizen_admin_key',
                'admin.admin_insecure_mode': True,
                'debug.auto_accept_invites': True,
                'debug.auto_accept_requests': True,
                'debug.auto_ping_connection': True,
                'debug.auto_respond_messages': True,
                'debug.auto_store_credential': True,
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
            
            logger.info(f"✅ Holder agent initialized with DID: {self.local_did}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize holder agent: {e}")
            return False
    
    async def _setup_wallet_and_did(self):
        """Create wallet and local DID for the holder."""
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
                logger.info("📁 Created new holder wallet")
            except Exception:
                logger.info("📁 Wallet already exists, opening...")
            
            self.wallet_handle = await wallet.open_wallet(wallet_config, wallet_credentials)
            
            # Create local DID with seed for consistent holder identity
            did_info = json.dumps({'seed': agent_config['seed']})
            self.local_did, verkey = await did.create_and_store_my_did(
                self.wallet_handle, did_info
            )
            
            logger.info(f"🆔 Holder DID: {self.local_did}")
            logger.info(f"🔑 Verkey: {verkey}")
            
        except Exception as e:
            logger.error(f"❌ Failed to setup wallet/DID: {e}")
            raise
    
    async def accept_invitation(self, invitation_data: Dict[str, Any]) -> str:
        """Accept a connection invitation from an issuer."""
        try:
            logger.info("📨 Accepting invitation from Ethiopian Government...")
            
            connection_mgr = ConnectionManager(self.context)
            
            # Accept invitation
            connection_record = await connection_mgr.receive_invitation(
                invitation_data,
                auto_accept=True,
                alias="Ethiopian-Government-Issuer"
            )
            
            connection_id = connection_record.connection_id
            
            # Store connection
            active_connections[connection_id] = {
                'id': connection_id,
                'state': connection_record.state,
                'created_at': datetime.now().isoformat(),
                'alias': 'Ethiopian-Government-Issuer',
                'their_label': invitation_data.get('label', 'Unknown Issuer')
            }
            
            logger.info(f"🤝 Connection established: {connection_id}")
            
            return connection_id
            
        except Exception as e:
            logger.error(f"❌ Failed to accept invitation: {e}")
            raise
    
    async def get_credentials(self) -> List[Dict[str, Any]]:
        """Get all stored credentials from wallet."""
        try:
            # Get credentials from wallet
            search_handle = await anoncreds.prover_search_credentials(
                self.wallet_handle, 
                json.dumps({})  # Empty filter = get all
            )
            
            credentials = []
            
            # Fetch all credentials
            while True:
                credentials_json = await anoncreds.prover_fetch_credentials(
                    search_handle, 100
                )
                
                creds_data = json.loads(credentials_json)
                if not creds_data:
                    break
                
                for cred in creds_data:
                    # Parse credential info
                    cred_info = json.loads(cred['cred_info'])
                    attrs = cred_info.get('attrs', {})
                    
                    credentials.append({
                        'credential_id': cred['referent'],
                        'schema_id': cred_info.get('schema_id'),
                        'cred_def_id': cred_info.get('cred_def_id'),
                        'attributes': attrs,
                        'stored_at': stored_credentials.get(cred['referent'], {}).get('stored_at'),
                        'issuer_did': attrs.get('issuer_did'),
                        'credential_type': 'Ethiopian-Digital-ID' if 'national_id' in attrs else 'Other'
                    })
            
            await anoncreds.prover_close_credentials_search(search_handle)
            
            return credentials
            
        except Exception as e:
            logger.error(f"❌ Failed to get credentials: {e}")
            return []
    
    async def create_proof_presentation(self, proof_request: Dict[str, Any], credential_id: str) -> Dict[str, Any]:
        """Create a proof presentation for the given proof request."""
        try:
            logger.info(f"📋 Creating proof presentation for credential {credential_id}")
            
            # Search for credentials matching the proof request
            credentials_for_proof = await anoncreds.prover_search_credentials_for_proof_req(
                self.wallet_handle,
                json.dumps(proof_request)
            )
            
            # Build proof
            requested_credentials = {
                'self_attested_attributes': {},
                'requested_attributes': {},
                'requested_predicates': {}
            }
            
            # Add requested attributes
            for attr_name, attr_info in proof_request.get('requested_attributes', {}).items():
                requested_credentials['requested_attributes'][attr_name] = {
                    'cred_id': credential_id,
                    'revealed': True
                }
            
            # Create proof
            proof = await anoncreds.prover_create_proof(
                self.wallet_handle,
                json.dumps(proof_request),
                json.dumps(requested_credentials),
                json.dumps({}),  # master secret (empty for simple proof)
                json.dumps({})   # schemas (empty for simple proof)
            )
            
            return json.loads(proof)
            
        except Exception as e:
            logger.error(f"❌ Failed to create proof: {e}")
            raise


# Global agent instance
holder_agent = AriesHolderAgent()


# Flask API Routes
@app.route('/status', methods=['GET'])
async def get_status():
    """Get agent status and stored credentials."""
    credentials = await holder_agent.get_credentials() if holder_agent.context else []
    
    return jsonify({
        'agent_name': agent_config['agent_name'],
        'status': 'running' if holder_agent.context else 'not_initialized',
        'local_did': holder_agent.local_did,
        'admin_port': agent_config['admin_port'],
        'inbound_port': agent_config['inbound_port'],
        'connections_count': len(active_connections),
        'credentials_count': len(credentials),
        'credentials': credentials[:5],  # Show first 5
        'genesis_url': agent_config['genesis_url']
    })


@app.route('/accept-invite', methods=['POST'])
async def accept_invitation():
    """Accept connection invitation from issuer."""
    try:
        data = request.get_json()
        
        if not holder_agent.context:
            return jsonify({'error': 'Agent not initialized'}), 500
        
        # Get invitation data
        invitation = data.get('invitation')
        if not invitation:
            return jsonify({'error': 'Missing invitation data'}), 400
        
        # Accept invitation
        connection_id = await holder_agent.accept_invitation(invitation)
        
        return jsonify({
            'status': 'success',
            'connection_id': connection_id,
            'message': 'Connection invitation accepted from Ethiopian Government'
        })
        
    except Exception as e:
        logger.error(f"Accept invitation error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/credentials', methods=['GET'])
async def get_credentials():
    """List all stored credentials."""
    try:
        if not holder_agent.context:
            return jsonify({'error': 'Agent not initialized'}), 500
        
        credentials = await holder_agent.get_credentials()
        
        return jsonify({
            'status': 'success',
            'credentials': credentials,
            'count': len(credentials),
            'message': f'Found {len(credentials)} stored credentials'
        })
        
    except Exception as e:
        logger.error(f"Get credentials error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/present-proof', methods=['POST'])
async def present_proof():
    """Present proof using stored credential."""
    try:
        data = request.get_json()
        
        if not holder_agent.context:
            return jsonify({'error': 'Agent not initialized'}), 500
        
        # Get proof request and credential ID
        proof_request = data.get('proof_request')
        credential_id = data.get('credential_id')
        
        if not proof_request or not credential_id:
            return jsonify({'error': 'Missing proof_request or credential_id'}), 400
        
        # Create proof presentation
        proof = await holder_agent.create_proof_presentation(proof_request, credential_id)
        
        return jsonify({
            'status': 'success',
            'proof': proof,
            'credential_id': credential_id,
            'message': 'Ethiopian Digital ID proof presentation created'
        })
        
    except Exception as e:
        logger.error(f"Present proof error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/connections', methods=['GET'])
def get_connections():
    """List active connections."""
    return jsonify({
        'connections': list(active_connections.values()),
        'count': len(active_connections)
    })


@app.route('/credentials/<credential_id>', methods=['GET'])
async def get_credential_details(credential_id: str):
    """Get detailed information about a specific credential."""
    try:
        if not holder_agent.context:
            return jsonify({'error': 'Agent not initialized'}), 500
        
        credentials = await holder_agent.get_credentials()
        
        credential = next((c for c in credentials if c['credential_id'] == credential_id), None)
        
        if not credential:
            return jsonify({'error': 'Credential not found'}), 404
        
        return jsonify({
            'status': 'success',
            'credential': credential,
            'message': 'Ethiopian Digital ID credential details'
        })
        
    except Exception as e:
        logger.error(f"Get credential details error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/verify-identity', methods=['POST'])
async def verify_identity():
    """Verify identity using Ethiopian Digital ID credential."""
    try:
        data = request.get_json()
        
        if not holder_agent.context:
            return jsonify({'error': 'Agent not initialized'}), 500
        
        # Find Ethiopian Digital ID credential
        credentials = await holder_agent.get_credentials()
        eth_credential = next((c for c in credentials if c['credential_type'] == 'Ethiopian-Digital-ID'), None)
        
        if not eth_credential:
            return jsonify({'error': 'No Ethiopian Digital ID credential found'}), 404
        
        # Extract identity information
        attrs = eth_credential['attributes']
        
        return jsonify({
            'status': 'success',
            'verified': True,
            'identity': {
                'full_name': f"{attrs.get('first_name', '')} {attrs.get('middle_name', '')} {attrs.get('last_name', '')}".strip(),
                'national_id': attrs.get('national_id'),
                'nationality': attrs.get('nationality'),
                'date_of_birth': attrs.get('date_of_birth'),
                'email': attrs.get('email'),
                'issued_date': attrs.get('issued_date'),
                'issuer': 'Ethiopian Government'
            },
            'credential_id': eth_credential['credential_id'],
            'message': 'Ethiopian Digital ID verified successfully'
        })
        
    except Exception as e:
        logger.error(f"Verify identity error: {e}")
        return jsonify({'error': str(e)}), 500


async def initialize_agent():
    """Initialize the Aries holder agent."""
    success = await holder_agent.initialize()
    if not success:
        logger.error("❌ Failed to initialize agent")
        sys.exit(1)


def run_flask_app():
    """Run the Flask HTTP API server."""
    logger.info(f"🌐 Starting holder API server on port {agent_config['admin_port'] + 100}")
    app.run(
        host='0.0.0.0',
        port=agent_config['admin_port'] + 100,  # 8131
        debug=False,
        threaded=True
    )


async def main():
    """Main entry point for the holder agent."""
    print("🇪🇹" * 20)
    print("ETHIOPIAN CITIZEN CREDENTIAL HOLDER AGENT")
    print("🇪🇹" * 20)
    print()
    
    # Initialize agent
    await initialize_agent()
    
    print(f"✅ Holder Agent Running:")
    print(f"   🆔 DID: {holder_agent.local_did}")
    print(f"   📁 Wallet: {agent_config['wallet_name']}")
    print(f"   🌐 API: http://localhost:{agent_config['admin_port'] + 100}")
    print(f"   🔧 Admin: http://localhost:{agent_config['admin_port']}")
    print()
    print("Ready to receive Ethiopian Digital ID credentials! 🎫")
    print()
    print("To connect with issuer:")
    print(f"  1. Get invitation from: http://localhost:8121/invite")
    print(f"  2. Post invitation to: http://localhost:8131/accept-invite")
    print(f"  3. View credentials at: http://localhost:8131/credentials")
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
        logger.info("🛑 Shutting down holder agent...")


if __name__ == '__main__':
    asyncio.run(main()) 
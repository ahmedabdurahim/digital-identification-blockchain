"""
Flask CLI Commands for Ethiopian Digital ID Blockchain Management
===============================================================

Custom CLI commands for managing the blockchain integration:
- ledger-status: Check Indy ledger and blockchain client status
- init-blockchain: Manually initialize blockchain client
- reset-ledger: Reset ledger data (development only)
"""

import click
from flask.cli import with_appcontext
from app.services.blockchain_init import get_blockchain_status, run_async, initialize_blockchain


@click.command('ledger-status')
@with_appcontext
def ledger_status():
    """Check the status of the Indy ledger and blockchain client."""
    status = get_blockchain_status()
    
    print("🇪🇹 Ethiopian Digital ID - Blockchain Status")
    print("=" * 50)
    print(f"Docker Available: {'✅' if status['docker_available'] else '❌'}")
    print(f"Ledger Running: {'✅' if status['ledger_running'] else '❌'}")
    print(f"Ledger Accessible: {'✅' if status['ledger_accessible'] else '❌'}")
    print(f"Genesis File: {'✅' if status['genesis_file_exists'] else '❌'}")
    print(f"Ledger URL: {status['ledger_url']}")
    
    if status['blockchain_client']:
        client_status = status['blockchain_client']
        print("\nBlockchain Client:")
        print(f"  Initialized: {'✅' if client_status['initialized'] else '❌'}")
        print(f"  Issuer DID: {client_status['issuer_did']}")
        print(f"  Schema ID: {client_status['schema_id']}")
        print(f"  Cred Def ID: {client_status['cred_def_id']}")
        print(f"  Pool: {client_status['pool_name']}")
        print(f"  Wallet: {client_status['wallet_name']}")
    else:
        print("\nBlockchain Client: ❌ Not initialized")


@click.command('init-blockchain')
@with_appcontext
def init_blockchain():
    """Manually initialize the blockchain client."""
    from flask import current_app
    
    try:
        print("🇪🇹 Initializing Ethiopian Digital ID blockchain...")
        blockchain_client = run_async(initialize_blockchain())
        current_app.config['LEDGER_CLIENT'] = blockchain_client
        print("✅ Blockchain client initialized successfully!")
    except Exception as e:
        print(f"❌ Blockchain initialization failed: {e}")


def register_cli_commands(app):
    """Register all CLI commands with the Flask app."""
    app.cli.add_command(ledger_status)
    app.cli.add_command(init_blockchain) 
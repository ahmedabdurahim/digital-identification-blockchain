"""
Flask Application Factory for Digital Identity Platform with Algorand Blockchain Integration
"""
import logging
from flask import Flask
from app.extensions import mongo, jwt
from app.config import Config
import click


def create_app(config_class=Config):
    """
    Flask application factory pattern.
    
    Args:
        config_class: Configuration class to use
        
    Returns:
        Flask: Configured Flask application
    """
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions
    mongo.init_app(app)
    jwt.init_app(app)
    
    # Initialize audit middleware for request logging and RBAC
    from app.middleware.audit_middleware import AuditMiddleware
    audit_middleware = AuditMiddleware(app)
    
    # Initialize Algorand blockchain service
    try:
        from app.services.algorand_service import get_algorand_service
        logging.info("🇪🇹 Initializing Ethiopian Digital ID with Algorand blockchain...")
        
        # Initialize Algorand service
        algorand_service = get_algorand_service()
        app.config['ALGORAND_SERVICE'] = algorand_service
        
        if algorand_service.initialized:
            logging.info("✅ Algorand blockchain integration ready!")
        else:
            logging.warning("⚠️ Algorand network not accessible - running in offline mode")
            
    except Exception as e:
        logging.error(f"❌ Algorand initialization failed: {e}")
        logging.warning("⚠️ Continuing without blockchain - identities will be stored locally only")
        app.config['ALGORAND_SERVICE'] = None
    
    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.users import users_bp
    from app.routes.issuers import issuers_bp
    from app.routes.verifiers import verifiers_bp
    from app.routes.governance import governance_bp
    from app.routes.government import government_bp
    from app.routes.credentials import credentials_bp
    from app.routes.frontend import frontend_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.signup import signup_bp
    from app.routes.user_portal import user_portal_bp
    from app.routes.government_services import gov_services_bp

    app.register_blueprint(frontend_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(signup_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(issuers_bp)
    app.register_blueprint(verifiers_bp)
    app.register_blueprint(governance_bp)
    app.register_blueprint(government_bp)
    app.register_blueprint(credentials_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(user_portal_bp)
    app.register_blueprint(gov_services_bp)
    
    # Register CLI commands
    @app.cli.command('blockchain-status')
    def blockchain_status():
        """Check the status of the Algorand blockchain service."""
        from app.services.algorand_service import get_blockchain_status
        
        status = get_blockchain_status()
        
        print("🇪🇹 Ethiopian Digital ID - Algorand Blockchain Status")
        print("=" * 60)
        
        if 'error' in status:
            print(f"❌ Error: {status['error']}")
            return
        
        print(f"Initialized: {'✅' if status['initialized'] else '❌'}")
        print(f"Network: {status['network']}")
        print(f"Algod URL: {status['algod_address']}")
        
        if status.get('network_status'):
            network_status = status['network_status']
            if network_status.get('connected'):
                print(f"Network Connected: ✅")
                print(f"Genesis ID: {network_status['genesis_id'][:16]}...")
                print(f"Latest Round: {network_status['last_round']}")
            else:
                print(f"Network Connected: ❌")
                if 'error' in network_status:
                    print(f"Error: {network_status['error']}")
        
        if status.get('current_round'):
            print(f"Current Round: {status['current_round']}")
            print(f"Network Healthy: {'✅' if status.get('network_healthy') else '❌'}")
    
    @app.cli.command('test-algorand')
    def test_algorand():
        """Test Algorand blockchain connectivity and account creation."""
        from app.services.algorand_service import get_algorand_service
        
        print("🇪🇹 Testing Algorand Integration")
        print("=" * 40)
        
        service = get_algorand_service()
        
        if not service.initialized:
            print("❌ Algorand service not initialized")
            return
        
        # Test account creation
        try:
            test_user_data = {
                'email': 'test@example.com',
                'user_id': 'test_user_123',
                'full_name': 'Test User',
                'national_id': 'TEST123456789'
            }
            
            print("🔄 Creating test account...")
            account_info = service.create_user_account(test_user_data)
            
            print(f"✅ Test account created:")
            print(f"   Address: {account_info['address']}")
            print(f"   Network: {account_info['network']}")
            print(f"   Created: {account_info['created_at']}")
            
            # Test balance check
            balance_info = service.get_account_balance(account_info['address'])
            if 'error' not in balance_info:
                print(f"   Balance: {balance_info['balance_algos']} ALGO")
            else:
                print(f"   Balance: New account (0 ALGO)")
            
        except Exception as e:
            print(f"❌ Test failed: {e}")
    
    @app.cli.command('setup-treasury')
    def setup_treasury():
        """Set up a treasury account for automatic funding."""
        from algosdk import account, mnemonic
        
        print("🏛️ Ethiopian Digital ID - Treasury Account Setup")
        print("=" * 55)
        
        # Generate treasury account
        private_key, address = account.generate_account()
        account_mnemonic = mnemonic.from_private_key(private_key)
        
        print("✅ Treasury account generated:")
        print(f"   Address: {address}")
        print(f"   Private Key: {private_key}")
        print(f"   Mnemonic: {account_mnemonic}")
        
        print("\n🔐 Security Instructions:")
        print("1. Store the private key securely (environment variable)")
        print("2. Fund this account with ALGO for automatic user funding")
        print("3. Set TREASURY_PRIVATE_KEY environment variable")
        
        network = app.config.get('ALGORAND_NETWORK', 'TestNet')
        if network.lower() == 'testnet':
            print(f"\n💰 Fund TestNet account:")
            print(f"   URL: https://testnet.algoexplorer.io/dispenser")
            print(f"   Address: {address}")
        else:
            print(f"\n💰 Fund MainNet account with real ALGO")
        
        print(f"\n🔧 Environment Variable:")
        print(f"   TREASURY_PRIVATE_KEY={private_key}")
    
    @app.cli.command('fund-user')
    @click.argument('address')
    def fund_user(address):
        """Manually fund a user account from treasury."""
        from app.services.algorand_funding_service import get_funding_service
        
        print(f"🪙 Funding user account: {address}")
        print("=" * 50)
        
        funding_service = get_funding_service()
        user_data = {
            'email': 'manual@funding.com',
            'user_id': 'manual_funding',
            'full_name': 'Manual Funding'
        }
        
        result = funding_service.fund_new_user_account(address, user_data)
        
        if result.get('funded'):
            print(f"✅ Funding successful!")
            print(f"   Amount: {result.get('amount_algos', 0)} ALGO")
            print(f"   Transaction: {result.get('transaction_id', 'N/A')}")
            print(f"   Method: {result.get('method', 'N/A')}")
        else:
            print(f"❌ Funding failed: {result.get('reason', 'Unknown')}")
            if result.get('manual_funding_url'):
                print(f"   Manual funding: {result['manual_funding_url']}")
    
    return app 
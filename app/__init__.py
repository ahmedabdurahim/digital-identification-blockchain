"""
Flask Application Factory for Digital Identity Platform with Blockchain Integration
"""
import asyncio
import logging
from flask import Flask
from app.extensions import mongo, jwt
from app.config import Config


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
    
    # Initialize blockchain service
    from app.services.blockchain_service import get_blockchain_service
    get_blockchain_service(app)
    
    # Initialize Indy ledger and blockchain client
    try:
        from app.services.blockchain_init import initialize_blockchain, run_async
        logging.info("🇪🇹 Initializing Ethiopian Digital ID blockchain...")
        
        # Run blockchain initialization asynchronously
        blockchain_client = run_async(initialize_blockchain())
        app.config['LEDGER_CLIENT'] = blockchain_client
        
        logging.info("✅ Blockchain integration ready!")
    except Exception as e:
        logging.error(f"❌ Blockchain initialization failed: {e}")
        logging.warning("⚠️ Continuing without blockchain - DIDs will be stored locally only")
        app.config['LEDGER_CLIENT'] = None
    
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
    
    # Register CLI commands
    @app.cli.command('ledger-status')
    def ledger_status():
        """Check the status of the Indy ledger and blockchain client."""
        from app.services.blockchain_init import get_blockchain_status
        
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
    
    return app 
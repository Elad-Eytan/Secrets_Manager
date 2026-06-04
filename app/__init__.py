"""
Flask Application Factory
"""
from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from dotenv import load_dotenv
import os
from app.utilities.encryption import EncryptionManager

# Load environment variables
load_dotenv()

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()


def create_app(config_name=None):
    """
    Application factory function
    
    Args:
        config_name (str): Configuration environment name
        
    Returns:
        Flask: Configured Flask application instance
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    
    # Import config
    from config import config
    app.config.from_object(config.get(config_name, config['default']))
    
    # Initialize encryption key.
    # The key MUST come from the environment and stay constant across restarts:
    # if a fresh key is generated on every boot, every secret already stored is
    # encrypted with the old key and can never be decrypted again. We only fall
    # back to a generated key as a last resort and warn loudly when we do.
    encryption_key = os.environ.get('ENCRYPTION_KEY')
    if not encryption_key:
        import warnings
        encryption_key = EncryptionManager.generate_key()
        warnings.warn(
            'ENCRYPTION_KEY is not set! A temporary key was generated for this '
            'run only. Any secrets stored now will become UNDECRYPTABLE after a '
            'restart. Set ENCRYPTION_KEY in your .env file to persist secrets.'
        )
    app.config['ENCRYPTION_KEY'] = encryption_key
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    
    # Import models to register them with SQLAlchemy
    from app.models import User, Secret, SharedSecret
    
    # Set user loader for Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Create tables
    with app.app_context():
        db.create_all()
    
    # Register blueprints
    from app.routes import auth_bp, secrets_bp, sharing_bp, frontend_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(secrets_bp)
    app.register_blueprint(sharing_bp)
    app.register_blueprint(frontend_bp)
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Resource not found'}), 404
    
    @app.errorhandler(500)
    def server_error(error):
        return jsonify({'error': 'Internal server error'}), 500
    
    @app.route('/')
    def index():
        """Home page"""
        return jsonify({
            'message': 'Welcome to Secure Secrets Manager',
            'version': '1.0.0',
            'endpoints': {
                'auth': {
                    'register': 'POST /api/auth/register',
                    'login': 'POST /api/auth/login',
                    'logout': 'POST /api/auth/logout',
                    'profile': 'GET /api/auth/profile'
                },
                'secrets': {
                    'create': 'POST /api/secrets',
                    'list': 'GET /api/secrets',
                    'get': 'GET /api/secrets/<id>',
                    'update': 'PUT /api/secrets/<id>',
                    'delete': 'DELETE /api/secrets/<id>'
                },
                'sharing': {
                    'create_share': 'POST /api/secrets/<id>/share',
                    'access_share': 'GET /api/share/<token>',
                    'list_shares': 'GET /api/secrets/<id>/shares',
                    'revoke_share': 'DELETE /api/share/<token>'
                }
            }
        }), 200
    
    @app.shell_context_processor
    def make_shell_context():
        """Make shell context for flask shell command"""
        return {'db': db, 'User': User, 'Secret': Secret, 'SharedSecret': SharedSecret}
    
    return app

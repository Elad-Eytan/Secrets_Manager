"""
Authentication and permission decorators
"""
from functools import wraps
from flask import jsonify, request, current_app
from flask_login import current_user


def require_json(f):
    """Decorator to require JSON content type"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not request.is_json:
            return jsonify({'error': 'Request must be JSON'}), 400
        return f(*args, **kwargs)
    return decorated_function


def check_secret_ownership(f):
    """
    Decorator to check if current user owns the secret
    
    Pass secret_id as URL parameter
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from app.models import Secret  # Lazy import to avoid circular imports
        
        secret_id = kwargs.get('secret_id')
        
        if not secret_id:
            return jsonify({'error': 'Secret ID required'}), 400
        
        secret = Secret.query.get(secret_id)
        
        if not secret:
            return jsonify({'error': 'Secret not found'}), 404
        
        if secret.user_id != current_user.id:
            return jsonify({'error': 'Unauthorized: You do not own this secret'}), 403
        
        kwargs['secret'] = secret
        return f(*args, **kwargs)
    
    return decorated_function


def validate_shared_secret_token(f):
    """
    Decorator to validate and check shared secret token
    
    Pass token as URL parameter
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from app.models import SharedSecret  # Lazy import to avoid circular imports
        
        token = kwargs.get('token')
        
        if not token:
            return jsonify({'error': 'Token required'}), 400
        
        shared = SharedSecret.query.filter_by(token=token).first()
        
        if not shared:
            return jsonify({'error': 'Invalid or expired token'}), 404
        
        if not shared.is_valid():
            return jsonify({'error': 'Share link has expired or access limit reached'}), 403
        
        kwargs['shared_secret'] = shared
        return f(*args, **kwargs)
    
    return decorated_function

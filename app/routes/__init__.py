"""
Routes package - API routes and views
"""
from .auth import auth_bp
from .secrets import secrets_bp
from .sharing import sharing_bp
from .frontend import frontend_bp

__all__ = ['auth_bp', 'secrets_bp', 'sharing_bp', 'frontend_bp']

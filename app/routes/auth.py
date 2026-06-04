"""
Authentication routes (register, login, logout)
"""
from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, current_user
from app import db
from app.models import User
from app.utilities.decorators import require_json

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
@require_json
def register():
    """
    Register a new user
    
    Expected JSON:
    {
        "username": "user123",
        "email": "user@example.com",
        "password": "securepassword123"
    }
    """
    data = request.get_json()
    
    # Validation
    if not data.get('username'):
        return jsonify({'error': 'Username is required'}), 400
    
    if not data.get('email'):
        return jsonify({'error': 'Email is required'}), 400
    
    if not data.get('password'):
        return jsonify({'error': 'Password is required'}), 400
    
    if len(data.get('password', '')) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400
    
    # Check if username or email already exists
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'Username already taken'}), 409
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email already registered'}), 409
    
    # Create new user
    user = User(
        username=data['username'],
        email=data['email']
    )
    user.set_password(data['password'])
    
    try:
        db.session.add(user)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Registration failed: {str(e)}'}), 500
    
    return jsonify({
        'message': 'User registered successfully',
        'user': user.to_dict()
    }), 201


@auth_bp.route('/login', methods=['POST'])
@require_json
def login():
    """
    Authenticate user and create session
    
    Expected JSON:
    {
        "username": "user123",
        "password": "securepassword123"
    }
    """
    data = request.get_json()
    
    if not data.get('username'):
        return jsonify({'error': 'Username is required'}), 400
    
    if not data.get('password'):
        return jsonify({'error': 'Password is required'}), 400
    
    # Find user
    user = User.query.filter_by(username=data['username']).first()
    
    if not user or not user.check_password(data['password']):
        return jsonify({'error': 'Invalid username or password'}), 401
    
    # Login user
    login_user(user, remember=data.get('remember', False))
    
    return jsonify({
        'message': 'Login successful',
        'user': user.to_dict()
    }), 200


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """Logout current user"""
    logout_user()
    return jsonify({'message': 'Logout successful'}), 200


@auth_bp.route('/profile', methods=['GET'])
def profile():
    """Get current user profile"""
    if not current_user.is_authenticated:
        return jsonify({'error': 'Not authenticated'}), 401
    
    return jsonify({
        'user': current_user.to_dict()
    }), 200

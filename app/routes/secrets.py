"""
Secret management routes
"""
from flask import Blueprint, request, jsonify, current_app
from flask_login import current_user, login_required
from app import db
from app.models import Secret, User
from app.utilities.decorators import require_json, check_secret_ownership
from app.utilities.secret_utils import (
    encrypt_and_store_secret,
    decrypt_secret,
    validate_secret_input
)

secrets_bp = Blueprint('secrets', __name__, url_prefix='/api/secrets')


@secrets_bp.before_request
def require_auth():
    """Require authentication for all secret endpoints"""
    if not current_user.is_authenticated:
        return jsonify({'error': 'Authentication required'}), 401


@secrets_bp.route('', methods=['POST'])
@require_json
def create_secret():
    """
    Store a new secret (encrypted)
    
    Expected JSON:
    {
        "name": "My API Key",
        "value": "sk-123456789...",
        "description": "Production API key",
        "tags": "api,production",
        "type": "api_key"
    }
    """
    data = request.get_json()
    
    # Validate input
    is_valid, error_msg = validate_secret_input(
        data.get('name'),
        data.get('value')
    )
    
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    try:
        # Encrypt and store secret
        secret = encrypt_and_store_secret(
            user_id=current_user.id,
            secret_value=data.get('value'),
            name=data.get('name'),
            description=data.get('description', ''),
            tags=data.get('tags', ''),
            secret_type=data.get('type', 'api_key'),
            user_password=data.get('password')  # Optional password encryption
        )
        
        db.session.add(secret)
        db.session.commit()
        
        return jsonify({
            'message': 'Secret created successfully',
            'secret': secret.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to create secret: {str(e)}'}), 500


@secrets_bp.route('', methods=['GET'])
def list_secrets():
    """List all secrets for the authenticated user"""
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        # Validate pagination
        if page < 1 or per_page < 1 or per_page > 100:
            return jsonify({'error': 'Invalid pagination parameters'}), 400
        
        # Query secrets
        secrets_query = Secret.query.filter_by(user_id=current_user.id).order_by(
            Secret.created_at.desc()
        )
        
        # Pagination
        paginated_secrets = secrets_query.paginate(page=page, per_page=per_page)
        
        return jsonify({
            'secrets': [s.to_dict() for s in paginated_secrets.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': paginated_secrets.total,
                'pages': paginated_secrets.pages
            }
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Failed to list secrets: {str(e)}'}), 500


@secrets_bp.route('/<secret_id>', methods=['GET'])
@check_secret_ownership
def get_secret(secret_id, secret):
    """
    Retrieve and decrypt a secret
    
    Query parameters:
    - password (optional): If secret was encrypted with a password
    """
    try:
        # Update access tracking
        secret.update_access_time()
        
        # Get password if provided
        password = request.args.get('password')
        
        # Decrypt secret
        decrypted_value = decrypt_secret(secret, password)
        
        return jsonify({
            'secret': secret.to_dict(),
            'value': decrypted_value
        }), 200
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve secret: {str(e)}'}), 500


@secrets_bp.route('/<secret_id>', methods=['PUT'])
@require_json
@check_secret_ownership
def update_secret(secret_id, secret):
    """
    Update secret metadata (name, description, tags)
    
    Expected JSON:
    {
        "name": "Updated Name",
        "description": "Updated description",
        "tags": "updated,tags"
    }
    """
    data = request.get_json()
    
    try:
        # Update allowed fields
        if 'name' in data:
            if not data['name']:
                return jsonify({'error': 'Secret name cannot be empty'}), 400
            secret.name = data['name']
        
        if 'description' in data:
            secret.description = data['description']
        
        if 'tags' in data:
            secret.tags = data['tags']
        
        db.session.commit()
        
        return jsonify({
            'message': 'Secret updated successfully',
            'secret': secret.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to update secret: {str(e)}'}), 500


@secrets_bp.route('/<secret_id>', methods=['DELETE'])
@check_secret_ownership
def delete_secret(secret_id, secret):
    """Delete a secret"""
    try:
        db.session.delete(secret)
        db.session.commit()
        
        return jsonify({'message': 'Secret deleted successfully'}), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to delete secret: {str(e)}'}), 500

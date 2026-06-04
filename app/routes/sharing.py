"""
Secret sharing routes (expiring links)
"""
from flask import Blueprint, request, jsonify
from flask_login import current_user, login_required
from datetime import datetime, timedelta
from app import db
from app.models import Secret, SharedSecret
from app.utilities.decorators import require_json, check_secret_ownership, validate_shared_secret_token
from app.utilities.secret_utils import decrypt_secret

sharing_bp = Blueprint('sharing', __name__, url_prefix='/api')


@sharing_bp.route('/secrets/<secret_id>/share', methods=['POST'])
@require_json
@check_secret_ownership
def create_share_link(secret_id, secret):
    """
    Generate a temporary shareable link for a secret
    
    Expected JSON:
    {
        "expiry_minutes": 60,
        "access_limit": 5,
        "description": "Share with team lead"
    }
    """
    data = request.get_json()
    
    try:
        # Validate expiry time
        expiry_minutes = data.get('expiry_minutes', 60)
        
        if expiry_minutes < 1 or expiry_minutes > 10080:  # Max 7 days
            return jsonify({'error': 'Expiry time must be between 1 minute and 7 days'}), 400
        
        expiry_time = datetime.utcnow() + timedelta(minutes=expiry_minutes)
        
        # Validate access limit
        access_limit = data.get('access_limit')
        if access_limit is not None:
            if access_limit < 1:
                return jsonify({'error': 'Access limit must be at least 1'}), 400
        
        # Create shared secret
        shared_secret = SharedSecret(
            secret_id=secret_id,
            user_id=current_user.id,
            token=SharedSecret.generate_token(),
            expiry_time=expiry_time,
            access_limit=access_limit,
            description=data.get('description', '')
        )
        
        db.session.add(shared_secret)
        db.session.commit()
        
        return jsonify({
            'message': 'Share link created successfully',
            'shared_secret': shared_secret.to_dict(),
            'share_url': f'/api/share/{shared_secret.token}'
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to create share link: {str(e)}'}), 500


@sharing_bp.route('/share/<token>', methods=['GET'])
@validate_shared_secret_token
def access_shared_secret(token, shared_secret):
    """
    Access a secret via shared link
    
    Query parameters:
    - password (optional): If secret was encrypted with a password
    """
    try:
        secret = shared_secret.secret
        
        # Get password if provided
        password = request.args.get('password')
        
        # Decrypt secret
        decrypted_value = decrypt_secret(secret, password)
        
        # Increment access counter
        shared_secret.increment_access()
        
        return jsonify({
            'secret': secret.to_dict(),
            'value': decrypted_value,
            'share_info': {
                'created_by': Secret.query.get(secret.id).owner.username if secret else None,
                'expires_at': shared_secret.expiry_time.isoformat(),
                'accesses_remaining': (
                    shared_secret.access_limit - shared_secret.access_count 
                    if shared_secret.access_limit else None
                )
            }
        }), 200
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Failed to access shared secret: {str(e)}'}), 500


@sharing_bp.route('/secrets/<secret_id>/shares', methods=['GET'])
@check_secret_ownership
def list_shares(secret_id, secret):
    """List all active share links for a secret"""
    try:
        shares = SharedSecret.query.filter_by(secret_id=secret_id).order_by(
            SharedSecret.created_at.desc()
        ).all()
        
        return jsonify({
            'shares': [s.to_dict() for s in shares]
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Failed to list shares: {str(e)}'}), 500


@sharing_bp.route('/share/<token>', methods=['DELETE'])
@login_required
@validate_shared_secret_token
def revoke_share_link(token, shared_secret):
    """Revoke a share link"""
    try:
        # Verify ownership
        if shared_secret.user_id != current_user.id:
            return jsonify({'error': 'Unauthorized: You did not create this share'}), 403
        
        db.session.delete(shared_secret)
        db.session.commit()
        
        return jsonify({'message': 'Share link revoked successfully'}), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to revoke share: {str(e)}'}), 500

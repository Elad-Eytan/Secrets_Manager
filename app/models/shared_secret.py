"""
Shared Secret Model
"""
from app import db
from datetime import datetime, timedelta
import uuid
import secrets


class SharedSecret(db.Model):
    """
    Shared Secret model for generating temporary access tokens
    """
    __tablename__ = 'shared_secrets'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    secret_id = db.Column(db.String(36), db.ForeignKey('secrets.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Token for accessing shared secret
    token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    
    # Access control
    expiry_time = db.Column(db.DateTime, nullable=False)
    access_limit = db.Column(db.Integer, nullable=True)  # None = unlimited
    access_count = db.Column(db.Integer, default=0)
    
    # Metadata
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    accessed_at = db.Column(db.DateTime, nullable=True)
    
    def __repr__(self):
        return f'<SharedSecret token={self.token[:10]}...>'
    
    @staticmethod
    def generate_token():
        """
        Generate a secure random token
        
        Returns:
            str: Secure random token
        """
        return secrets.token_urlsafe(48)
    
    def is_valid(self):
        """
        Check if share link is still valid
        
        Returns:
            bool: True if link is valid and not expired
        """
        # Check expiry
        if datetime.utcnow() > self.expiry_time:
            return False
        
        # Check access limit
        if self.access_limit is not None and self.access_count >= self.access_limit:
            return False
        
        return True
    
    def increment_access(self):
        """Increment access counter and update access timestamp"""
        self.access_count += 1
        self.accessed_at = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'token': self.token,
            'expiry_time': self.expiry_time.isoformat(),
            'access_limit': self.access_limit,
            'access_count': self.access_count,
            'description': self.description,
            'created_at': self.created_at.isoformat(),
            'accessed_at': self.accessed_at.isoformat() if self.accessed_at else None,
            'is_valid': self.is_valid()
        }

"""
Secret Model
"""
from app import db
from datetime import datetime
import uuid


class Secret(db.Model):
    """
    Secret model for storing encrypted secrets with metadata
    """
    __tablename__ = 'secrets'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    tags = db.Column(db.String(500), nullable=True)  # Comma-separated tags
    
    # Encrypted data storage
    encrypted_data = db.Column(db.Text, nullable=False)  # Base64 encoded encrypted data
    encryption_salt = db.Column(db.Text, nullable=False)  # Base64 encoded salt
    
    # Metadata
    secret_type = db.Column(db.String(50), nullable=True)  # e.g., 'api_key', 'password', 'token'
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    accessed_at = db.Column(db.DateTime, nullable=True)
    access_count = db.Column(db.Integer, default=0)
    
    # Relationships
    shared_secrets = db.relationship('SharedSecret', backref='secret', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Secret {self.name}>'
    
    def update_access_time(self):
        """Update access timestamp and increment counter"""
        self.accessed_at = datetime.utcnow()
        self.access_count += 1
        db.session.commit()
    
    def to_dict(self, include_data=False):
        """
        Convert secret to dictionary
        
        Args:
            include_data (bool): Whether to include encrypted data (for storage)
            
        Returns:
            dict: Secret information
        """
        data = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'tags': [tag.strip() for tag in self.tags.split(',')] if self.tags else [],
            'secret_type': self.secret_type,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'accessed_at': self.accessed_at.isoformat() if self.accessed_at else None,
            'access_count': self.access_count
        }
        
        if include_data:
            data['encrypted_data'] = self.encrypted_data
            data['encryption_salt'] = self.encryption_salt
        
        return data

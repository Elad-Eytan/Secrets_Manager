"""
Share Audit Log Model - Track all accesses to shared secrets
"""
from app import db
from datetime import datetime


class ShareAuditLog(db.Model):
    """
    Audit log for tracking all accesses to shared secrets
    """
    __tablename__ = 'share_audit_logs'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: __import__('uuid').uuid4().hex)
    shared_secret_id = db.Column(db.String(36), db.ForeignKey('shared_secrets.id'), nullable=False, index=True)
    
    # Access information
    accessed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)  # IPv4 or IPv6
    user_agent = db.Column(db.String(500), nullable=True)
    
    # Access result
    access_status = db.Column(db.String(20), nullable=False)  # success, failed, expired, limit_reached
    status_reason = db.Column(db.String(255), nullable=True)
    
    # Request metadata
    referer = db.Column(db.String(500), nullable=True)
    country_code = db.Column(db.String(2), nullable=True)  # For future geo-blocking
    
    def __repr__(self):
        return f'<ShareAuditLog {self.id}>'
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'shared_secret_id': self.shared_secret_id,
            'accessed_at': self.accessed_at.isoformat(),
            'ip_address': self.ip_address,
            'user_agent': self.user_agent[:100] + '...' if self.user_agent and len(self.user_agent) > 100 else self.user_agent,
            'access_status': self.access_status,
            'status_reason': self.status_reason,
            'referer': self.referer,
            'country_code': self.country_code
        }

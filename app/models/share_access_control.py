"""
Share Access Control Model - Password protection and IP whitelisting for shares
"""
from app import db
import json


class ShareAccessControl(db.Model):
    """
    Access control rules for shared secrets (password protection, IP whitelisting)
    """
    __tablename__ = 'share_access_controls'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: __import__('uuid').uuid4().hex)
    shared_secret_id = db.Column(db.String(36), db.ForeignKey('shared_secrets.id'), unique=True, nullable=False)
    
    # Password protection
    password_protected = db.Column(db.Boolean, default=False)
    password_hash = db.Column(db.String(255), nullable=True)
    
    # IP whitelisting
    ip_whitelist_enabled = db.Column(db.Boolean, default=False)
    whitelisted_ips = db.Column(db.Text, nullable=True)  # JSON list of IPs
    
    # Metadata
    created_at = db.Column(db.DateTime, default=db.func.now())
    updated_at = db.Column(db.DateTime, default=db.func.now(), onupdate=db.func.now())
    
    # Relationship
    shared_secret = db.relationship('SharedSecret', backref='access_control', uselist=False)
    
    def __repr__(self):
        return f'<ShareAccessControl {self.id}>'
    
    def get_whitelist(self):
        """Get list of whitelisted IPs"""
        if self.whitelisted_ips:
            try:
                return json.loads(self.whitelisted_ips)
            except json.JSONDecodeError:
                return []
        return []
    
    def set_whitelist(self, ips):
        """Set list of whitelisted IPs"""
        self.whitelisted_ips = json.dumps(ips)
    
    def is_ip_allowed(self, ip_address):
        """Check if IP is whitelisted"""
        if not self.ip_whitelist_enabled:
            return True
        
        whitelist = self.get_whitelist()
        # Support CIDR notation in future
        return ip_address in whitelist or len(whitelist) == 0
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'shared_secret_id': self.shared_secret_id,
            'password_protected': self.password_protected,
            'ip_whitelist_enabled': self.ip_whitelist_enabled,
            'whitelisted_ips': self.get_whitelist(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

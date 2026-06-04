"""
Audit logging utilities for tracking access and security events
"""
from datetime import datetime
from flask import request, current_app


def log_share_access(shared_secret_id, access_status, status_reason=None):
    """
    Log access to a shared secret
    
    Args:
        shared_secret_id (str): ID of the shared secret
        access_status (str): Status of access (success/failed/expired/limit_reached)
        status_reason (str): Additional reason for the status
    """
    try:
        from app import db
        from app.models import ShareAuditLog
        
        audit_log = ShareAuditLog(
            shared_secret_id=shared_secret_id,
            accessed_at=datetime.utcnow(),
            ip_address=get_client_ip(),
            user_agent=request.headers.get('User-Agent', 'Unknown'),
            access_status=access_status,
            status_reason=status_reason,
            referer=request.headers.get('Referer', ''),
            country_code=get_country_code()
        )
        db.session.add(audit_log)
        db.session.commit()
    except Exception as e:
        current_app.logger.error(f"Failed to log share access: {str(e)}")
        try:
            from app import db
            db.session.rollback()
        except:
            pass


def log_secret_access(secret_id, user_id, action, details=None):
    """
    Log access to a secret
    
    Args:
        secret_id (str): ID of the secret
        user_id (int): ID of the user accessing the secret
        action (str): Action performed (view/edit/delete/share/export)
        details (dict): Additional details about the action
    """
    try:
        # This could be extended to a separate SecretAuditLog table
        current_app.logger.info(
            f"Secret Access Log: user_id={user_id}, secret_id={secret_id}, "
            f"action={action}, ip={get_client_ip()}, details={details}"
        )
    except Exception as e:
        current_app.logger.error(f"Failed to log secret access: {str(e)}")


def get_client_ip():
    """Get client IP address, accounting for proxies"""
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0].strip()
    return request.remote_addr or '127.0.0.1'


def get_country_code():
    """Get country code from IP (placeholder - would need GeoIP database)"""
    # TODO: Implement GeoIP lookup
    return None

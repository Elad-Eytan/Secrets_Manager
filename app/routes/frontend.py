"""
Frontend routes - Web UI pages for the Secrets Manager
"""
from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, current_app
from flask_login import login_required, current_user
from functools import wraps
from datetime import datetime, timedelta
from app import db
from app.models import Secret, SharedSecret, User, ShareAuditLog
from app.utilities import EncryptionManager, log_share_access, log_secret_access, InputValidator, ValidationError

frontend_bp = Blueprint('frontend', __name__)


def anonymous_required(f):
    """Decorator for routes that should only be accessible to anonymous users"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.is_authenticated:
            return redirect(url_for('frontend.dashboard'))
        return f(*args, **kwargs)
    return decorated_function


@frontend_bp.route('/')
def index():
    """Home page"""
    return render_template('index.html')


@frontend_bp.route('/register', methods=['GET', 'POST'])
@anonymous_required
def register():
    """User registration page"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        password_confirm = request.form.get('password_confirm', '')

        # Input validation
        try:
            username = InputValidator.validate_username(username)
            email = InputValidator.validate_email(email)
            password = InputValidator.validate_password(password)
        except ValidationError as e:
            flash(str(e), 'error')
            return redirect(url_for('frontend.register'))

        if password != password_confirm:
            flash('Passwords do not match', 'error')
            return redirect(url_for('frontend.register'))

        # Check if user exists
        if User.query.filter_by(username=username).first():
            flash('Username already taken', 'error')
            return redirect(url_for('frontend.register'))

        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return redirect(url_for('frontend.register'))

        # Create user
        try:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

            log_secret_access(None, user.id, 'register', {'username': username})
            flash('Account created successfully! Please login.', 'success')
            return redirect(url_for('frontend.login'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating account: {str(e)}', 'error')
            return redirect(url_for('frontend.register'))

    return render_template('register.html')


@frontend_bp.route('/login', methods=['GET', 'POST'])
@anonymous_required
def login():
    """User login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember')

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            from flask_login import login_user
            login_user(user, remember=remember == 'on')
            
            next_page = request.args.get('next')
            if next_page and next_page.startswith('/'):
                return redirect(next_page)
            return redirect(url_for('frontend.dashboard'))
        else:
            flash('Invalid username or password', 'error')

    return render_template('login.html')


@frontend_bp.route('/logout')
@login_required
def logout():
    """User logout"""
    from flask_login import logout_user
    logout_user()
    flash('You have been logged out', 'success')
    return redirect(url_for('frontend.index'))


@frontend_bp.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard"""
    now = datetime.utcnow()
    
    # Get statistics
    total_secrets = Secret.query.filter_by(user_id=current_user.id).count()
    active_shares = SharedSecret.query.filter(
        SharedSecret.user_id == current_user.id,
        SharedSecret.expiry_time > now
    ).count()
    
    total_accesses = db.session.query(ShareAuditLog).filter(
        ShareAuditLog.access_status == 'success'
    ).count()
    
    account_age = (now - current_user.created_at).days
    if account_age == 0:
        account_age_str = "Today"
    elif account_age == 1:
        account_age_str = "1 day"
    else:
        account_age_str = f"{account_age} days"

    stats = {
        'total_secrets': total_secrets,
        'active_shares': active_shares,
        'total_accesses': total_accesses,
        'account_age': account_age_str
    }

    # Get recent secrets
    recent_secrets = Secret.query.filter_by(user_id=current_user.id)\
        .order_by(Secret.created_at.desc()).limit(5).all()

    return render_template('dashboard.html', stats=stats, recent_secrets=recent_secrets)


@frontend_bp.route('/secrets')
@login_required
def list_secrets():
    """List all user's secrets"""
    page = request.args.get('page', 1, type=int)
    secrets = Secret.query.filter_by(user_id=current_user.id)\
        .order_by(Secret.created_at.desc())\
        .paginate(page=page, per_page=12)

    return render_template('secrets.html', secrets=secrets.items, pagination=secrets)


@frontend_bp.route('/secrets/create', methods=['GET', 'POST'])
@login_required
def create_secret():
    """Create a new secret"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        value = request.form.get('value', '').strip()
        description = request.form.get('description', '').strip()
        secret_type = request.form.get('secret_type', 'password')
        tags = request.form.get('tags', '').strip()

        # Input validation
        try:
            name = InputValidator.validate_secret_name(name)
            value = InputValidator.validate_secret_value(value)
            description = InputValidator.validate_description(description)
            secret_type = InputValidator.validate_secret_type(secret_type)
            tags = InputValidator.validate_tags(tags)
        except ValidationError as e:
            flash(str(e), 'error')
            return redirect(url_for('frontend.create_secret'))

        try:
            # Create and encrypt secret using the utility function
            from app.utilities import encrypt_and_store_secret
            secret = encrypt_and_store_secret(
                user_id=current_user.id,
                secret_value=value,
                name=name,
                description=description,
                tags=tags,
                secret_type=secret_type
            )

            db.session.add(secret)
            db.session.commit()

            # Log the action
            log_secret_access(secret.id, current_user.id, 'create', {
                'name': name,
                'type': secret_type,
                'tags': tags
            })

            flash(f'Secret "{name}" created successfully!', 'success')
            return redirect(url_for('frontend.view_secret', secret_id=secret.id))

        except Exception as e:
            db.session.rollback()
            flash(f'Error creating secret: {str(e)}', 'error')
            return redirect(url_for('frontend.create_secret'))

    return render_template('secret_form.html', secret=None)


@frontend_bp.route('/secrets/<secret_id>')
@login_required
def view_secret(secret_id):
    """View a secret"""
    secret = Secret.query.filter_by(id=secret_id, user_id=current_user.id).first()

    if not secret:
        flash('Secret not found', 'error')
        return redirect(url_for('frontend.list_secrets'))

    try:
        encryption_manager = EncryptionManager(current_app.config['ENCRYPTION_KEY'])
        secret_value = encryption_manager.decrypt_secret(secret.encrypted_data)
    except Exception as e:
        flash(f'Error decrypting secret: {str(e)}', 'error')
        secret_value = '[Unable to decrypt]'

    return render_template('secret_detail.html', secret=secret, secret_value=secret_value)


@frontend_bp.route('/secrets/<secret_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_secret(secret_id):
    """Edit a secret"""
    secret = Secret.query.filter_by(id=secret_id, user_id=current_user.id).first()

    if not secret:
        flash('Secret not found or access denied', 'error')
        return redirect(url_for('frontend.list_secrets'))

    # Decrypt for display
    try:
        encryption_manager = EncryptionManager(current_app.config['ENCRYPTION_KEY'])
        secret_value = encryption_manager.decrypt_secret(secret.encrypted_data)
        # Log access to edit page
        log_secret_access(secret.id, current_user.id, 'view_for_edit', {})
    except Exception as e:
        flash(f'Error decrypting secret: {str(e)}', 'error')
        secret_value = ''

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        secret_type = request.form.get('secret_type', secret.secret_type)
        tags = request.form.get('tags', '').strip()
        new_value = request.form.get('value', '').strip()

        # Input validation
        try:
            if name:
                name = InputValidator.validate_secret_name(name)
                secret.name = name
            
            description = InputValidator.validate_description(description)
            secret.description = description
            
            secret_type = InputValidator.validate_secret_type(secret_type)
            secret.secret_type = secret_type
            
            tags = InputValidator.validate_tags(tags)
            secret.tags = tags
            
            # Handle value update
            if new_value and new_value != secret_value:
                new_value = InputValidator.validate_secret_value(new_value)
                encryption_manager = EncryptionManager(current_app.config['ENCRYPTION_KEY'])
                secret.encrypted_data = encryption_manager.encrypt_secret(new_value)
        except ValidationError as e:
            flash(str(e), 'error')
            return render_template('secret_form.html', secret=secret, secret_value=secret_value)

        try:
            db.session.commit()
            # Log the update
            log_secret_access(secret.id, current_user.id, 'edit', {
                'fields_updated': ['name' if name else '', 'value' if new_value else '', 'tags' if tags else '']
            })
            flash('Secret updated successfully!', 'success')
            return redirect(url_for('frontend.view_secret', secret_id=secret.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating secret: {str(e)}', 'error')

    return render_template('secret_form.html', secret=secret, secret_value=secret_value)


@frontend_bp.route('/secrets/<secret_id>/delete', methods=['POST'])
@login_required
def delete_secret(secret_id):
    """Delete a secret"""
    secret = Secret.query.filter_by(id=secret_id, user_id=current_user.id).first()

    if not secret:
        flash('Secret not found or access denied', 'error')
        return redirect(url_for('frontend.list_secrets'))

    try:
        secret_name = secret.name
        # Delete associated shares
        SharedSecret.query.filter_by(secret_id=secret.id).delete()
        
        db.session.delete(secret)
        db.session.commit()

        # Log the deletion
        log_secret_access(secret.id, current_user.id, 'delete', {'name': secret_name})

        flash(f'Secret "{secret_name}" deleted successfully!', 'success')
        return redirect(url_for('frontend.list_secrets'))
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting secret: {str(e)}', 'error')
        return redirect(url_for('frontend.view_secret', secret_id=secret_id))


@frontend_bp.route('/secrets/<secret_id>/share', methods=['GET', 'POST'])
@login_required
def create_share(secret_id):
    """Create a share link"""
    secret = Secret.query.filter_by(id=secret_id, user_id=current_user.id).first()

    if not secret:
        flash('Secret not found or access denied', 'error')
        return redirect(url_for('frontend.list_secrets'))

    if request.method == 'POST':
        try:
            # Validate input
            expiry_hours_str = request.form.get('expiry_hours', '1')
            access_limit_str = request.form.get('access_limit', '')
            description = request.form.get('description', '').strip()

            expiry_hours = InputValidator.validate_expiry_hours(expiry_hours_str)
            access_limit = InputValidator.validate_access_limit(access_limit_str)
            description = InputValidator.validate_share_description(description)

            # Create share
            token = SharedSecret.generate_token()
            expiry_time = datetime.utcnow() + timedelta(hours=expiry_hours)

            share = SharedSecret(
                secret_id=secret.id,
                user_id=current_user.id,
                token=token,
                expiry_time=expiry_time,
                access_limit=access_limit or 0,
                description=description
            )

            db.session.add(share)
            db.session.commit()

            # Log the share creation
            log_secret_access(secret.id, current_user.id, 'share_create', {
                'token': token[:10] + '...',
                'expiry_hours': expiry_hours,
                'access_limit': access_limit
            })

            flash('Share link created successfully!', 'success')
            return redirect(url_for('frontend.manage_shares', secret_id=secret.id))

        except ValidationError as e:
            flash(str(e), 'error')
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating share: {str(e)}', 'error')

    return render_template('share_form.html', secret=secret)


@frontend_bp.route('/secrets/<secret_id>/shares')
@login_required
def manage_shares(secret_id):
    """Manage share links for a secret"""
    secret = Secret.query.filter_by(id=secret_id, user_id=current_user.id).first()

    if not secret:
        flash('Secret not found', 'error')
        return redirect(url_for('frontend.list_secrets'))

    shares = SharedSecret.query.filter_by(secret_id=secret.id)\
        .order_by(SharedSecret.created_at.desc()).all()

    now = datetime.utcnow()

    return render_template(
        'share_manage.html',
        secret=secret,
        shares=shares,
        now=now
    )


@frontend_bp.route('/shares/<share_id>/analytics')
@login_required
def share_analytics(share_id):
    """View analytics for a share link"""
    share = SharedSecret.query.get(share_id)

    if not share or share.user_id != current_user.id:
        flash('Share not found', 'error')
        return redirect(url_for('frontend.dashboard'))

    secret = share.secret

    # Get audit logs
    audit_logs = ShareAuditLog.query.filter_by(shared_secret_id=share.id)\
        .order_by(ShareAuditLog.accessed_at.desc()).all()

    # Calculate analytics
    total_accesses = len(audit_logs)
    successful_accesses = len([log for log in audit_logs if log.access_status == 'success'])
    failed_attempts = len([log for log in audit_logs if log.access_status == 'failed'])
    unique_ips = len(set(log.ip_address for log in audit_logs if log.ip_address))
    
    success_rate = int((successful_accesses / total_accesses * 100) if total_accesses > 0 else 0)

    analytics = {
        'total_accesses': total_accesses,
        'successful_accesses': successful_accesses,
        'failed_attempts': failed_attempts,
        'unique_ips': unique_ips,
        'success_rate': success_rate
    }

    return render_template(
        'share_analytics.html',
        share=share,
        secret=secret,
        audit_logs=audit_logs,
        analytics=analytics
    )


@frontend_bp.route('/share/<token>')
def access_share(token):
    """Access a shared secret via token"""
    share = SharedSecret.query.filter_by(token=token).first()

    if not share:
        return render_template('share_access.html', error='Share link not found'), 404

    # Check if valid
    now = datetime.utcnow()
    if share.expiry_time < now:
        error_msg = 'This share link has expired'
        log_audit(share.id, 'expired', error_msg)
        return render_template('share_access.html', error=error_msg), 410

    if share.access_limit > 0 and share.access_count >= share.access_limit:
        error_msg = 'This share link has reached its access limit'
        log_audit(share.id, 'limit_reached', error_msg)
        return render_template('share_access.html', error=error_msg), 410

    # Get client IP
    client_ip = request.remote_addr
    if request.headers.get('X-Forwarded-For'):
        client_ip = request.headers.get('X-Forwarded-For').split(',')[0].strip()

    try:
        secret = share.secret
        encryption_manager = EncryptionManager(current_app.config['ENCRYPTION_KEY'])
        secret_value = encryption_manager.decrypt_secret(secret.encrypted_data)

        # Update access count
        share.access_count += 1
        share.accessed_at = datetime.utcnow()
        db.session.commit()

        # Log successful access
        log_audit(share.id, 'success', None, client_ip)

        expiry_time = share.expiry_time.strftime('%B %d, %Y at %H:%M UTC')

        return render_template(
            'share_access.html',
            secret_value=secret_value,
            expiry_time=expiry_time,
            client_ip=client_ip
        )

    except Exception as e:
        log_audit(share.id, 'failed', str(e), client_ip)
        return render_template('share_access.html', error='Error accessing shared secret'), 500


@frontend_bp.route('/shares/<share_id>/revoke', methods=['POST'])
@login_required
def revoke_share(share_id):
    """Revoke a share link"""
    share = SharedSecret.query.get(share_id)

    if not share or share.user_id != current_user.id:
        flash('Share not found', 'error')
        return redirect(url_for('frontend.dashboard'))

    try:
        secret_id = share.secret_id
        db.session.delete(share)
        db.session.commit()

        flash('Share link revoked successfully!', 'success')
        return redirect(url_for('frontend.manage_shares', secret_id=secret_id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error revoking share: {str(e)}', 'error')
        return redirect(url_for('frontend.manage_shares', secret_id=share.secret_id))


@frontend_bp.route('/profile')
@login_required
def profile():
    """User profile page"""
    now = datetime.utcnow()
    
    total_secrets = Secret.query.filter_by(user_id=current_user.id).count()
    active_shares = SharedSecret.query.filter(
        SharedSecret.user_id == current_user.id,
        SharedSecret.expiry_time > now
    ).count()
    
    total_accesses = db.session.query(ShareAuditLog).filter(
        ShareAuditLog.access_status == 'success'
    ).count()
    
    failed_attempts = db.session.query(ShareAuditLog).filter(
        ShareAuditLog.access_status == 'failed'
    ).count()

    stats = {
        'total_secrets': total_secrets,
        'active_shares': active_shares,
        'total_accesses': total_accesses,
        'failed_attempts': failed_attempts
    }

    return render_template('profile.html', stats=stats, now=now)


@frontend_bp.route('/profile/change-password', methods=['POST'])
@login_required
def change_password():
    """Change user password"""
    old_password = request.form.get('old_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')

    if not current_user.check_password(old_password):
        flash('Current password is incorrect', 'error')
        return redirect(url_for('frontend.profile'))

    if new_password != confirm_password:
        flash('New passwords do not match', 'error')
        return redirect(url_for('frontend.profile'))

    if len(new_password) < 8:
        flash('New password must be at least 8 characters', 'error')
        return redirect(url_for('frontend.profile'))

    try:
        current_user.set_password(new_password)
        db.session.commit()
        flash('Password changed successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error changing password: {str(e)}', 'error')

    return redirect(url_for('frontend.profile'))


@frontend_bp.route('/profile/delete-account', methods=['POST'])
@login_required
def delete_account():
    """Delete user account"""
    password = request.form.get('password')

    if not current_user.check_password(password):
        flash('Password is incorrect', 'error')
        return redirect(url_for('frontend.profile'))

    try:
        user_id = current_user.id
        
        # Delete all user data
        Secret.query.filter_by(user_id=user_id).delete()
        SharedSecret.query.filter_by(user_id=user_id).delete()
        User.query.filter_by(id=user_id).delete()
        
        db.session.commit()

        from flask_login import logout_user
        logout_user()

        flash('Your account has been deleted', 'success')
        return redirect(url_for('frontend.index'))
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting account: {str(e)}', 'error')
        return redirect(url_for('frontend.profile'))


def log_audit(share_id, status, reason=None, ip_address=None):
    """Log share access"""
    try:
        log_entry = ShareAuditLog(
            shared_secret_id=share_id,
            access_status=status,
            status_reason=reason,
            ip_address=ip_address,
            user_agent=request.headers.get('User-Agent', '')[:500],
            referer=request.headers.get('Referer', '')[:500]
        )
        db.session.add(log_entry)
        db.session.commit()
    except Exception as e:
        print(f"Error logging audit: {e}")

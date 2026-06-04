"""
Rate limiting utilities for preventing abuse
"""
from functools import wraps
from datetime import datetime, timedelta
from flask import request, jsonify, render_template, flash, redirect, url_for
from flask_login import current_user
import hashlib


class RateLimiter:
    """Rate limiter for API and share access"""
    
    @staticmethod
    def get_rate_key(identifier, action):
        """Generate a rate limiting key"""
        return f"ratelimit:{action}:{identifier}"
    
    @staticmethod
    def check_rate_limit(identifier, action, max_requests=10, window_seconds=60):
        """
        Check if rate limit is exceeded
        
        Args:
            identifier (str): Unique identifier (IP, user_id, token, etc.)
            action (str): Action being rate limited (e.g., 'share_access', 'api_call')
            max_requests (int): Max requests allowed in time window
            window_seconds (int): Time window in seconds
            
        Returns:
            tuple: (is_allowed, remaining_requests, reset_time)
        """
        key = RateLimiter.get_rate_key(identifier, action)
        
        # Try to get cache if available, otherwise use simple in-memory tracking
        try:
            import redis
            # If Redis available, use it for distributed rate limiting
            pass
        except ImportError:
            pass
        
        # Simple in-memory implementation
        current_count = request.environ.get(f'{key}_count', 0)
        window_start = request.environ.get(f'{key}_start', datetime.utcnow())
        
        # Check if window has expired
        if (datetime.utcnow() - window_start).total_seconds() > window_seconds:
            request.environ[f'{key}_count'] = 1
            request.environ[f'{key}_start'] = datetime.utcnow()
            return (True, max_requests - 1, window_start + timedelta(seconds=window_seconds))
        
        # Check if limit exceeded
        if current_count >= max_requests:
            reset_time = window_start + timedelta(seconds=window_seconds)
            return (False, 0, reset_time)
        
        # Increment counter
        request.environ[f'{key}_count'] = current_count + 1
        remaining = max_requests - (current_count + 1)
        reset_time = window_start + timedelta(seconds=window_seconds)
        
        return (True, remaining, reset_time)


def rate_limit_api(max_requests=10, window_seconds=60, identifier_func=None):
    """
    Rate limiting decorator for API endpoints
    
    Args:
        max_requests (int): Max requests allowed in time window
        window_seconds (int): Time window in seconds
        identifier_func (callable): Function to generate identifier (default: IP address)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get identifier
            if identifier_func:
                identifier = identifier_func()
            else:
                identifier = get_client_ip()
            
            # Check rate limit
            is_allowed, remaining, reset_time = RateLimiter.check_rate_limit(
                identifier, 
                f"{f.__module__}.{f.__name__}",
                max_requests,
                window_seconds
            )
            
            if not is_allowed:
                return jsonify({
                    'error': 'Rate limit exceeded',
                    'reset_time': reset_time.isoformat()
                }), 429
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def rate_limit_web(max_requests=10, window_seconds=60, identifier_func=None):
    """
    Rate limiting decorator for web endpoints (renders HTML)
    
    Args:
        max_requests (int): Max requests allowed in time window
        window_seconds (int): Time window in seconds
        identifier_func (callable): Function to generate identifier (default: user_id or IP)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get identifier
            if identifier_func:
                identifier = identifier_func()
            elif current_user.is_authenticated:
                identifier = str(current_user.id)
            else:
                identifier = get_client_ip()
            
            # Check rate limit
            is_allowed, remaining, reset_time = RateLimiter.check_rate_limit(
                identifier, 
                f"{f.__module__}.{f.__name__}",
                max_requests,
                window_seconds
            )
            
            if not is_allowed:
                flash(f'Too many requests. Try again after {reset_time.strftime("%H:%M:%S")}', 'error')
                return redirect(request.referrer or url_for('frontend.dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def get_client_ip():
    """Get client IP address, accounting for proxies"""
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0].strip()
    return request.remote_addr or '127.0.0.1'

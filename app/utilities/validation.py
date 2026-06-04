"""
Input validation utilities for data sanitization and security
"""
import re
from urllib.parse import urlparse


class ValidationError(Exception):
    """Custom validation exception"""
    pass


class InputValidator:
    """Input validation and sanitization"""
    
    # Validation patterns
    USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_-]{3,32}$')
    EMAIL_PATTERN = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    NAME_PATTERN = re.compile(r'^[a-zA-Z0-9\s\-_.()]{1,255}$')
    TAG_PATTERN = re.compile(r'^[a-zA-Z0-9\-_]{1,50}$')
    URL_PATTERN = re.compile(r'^https?://')
    
    @staticmethod
    def validate_username(username):
        """
        Validate username
        
        Args:
            username (str): Username to validate
            
        Returns:
            str: Validated username
            
        Raises:
            ValidationError: If validation fails
        """
        if not username:
            raise ValidationError('Username is required')
        
        if not InputValidator.USERNAME_PATTERN.match(username):
            raise ValidationError('Username must be 3-32 characters (alphanumeric, underscore, hyphen)')
        
        return username.strip()
    
    @staticmethod
    def validate_email(email):
        """
        Validate email address
        
        Args:
            email (str): Email to validate
            
        Returns:
            str: Validated email (lowercased)
            
        Raises:
            ValidationError: If validation fails
        """
        if not email:
            raise ValidationError('Email is required')
        
        email = email.strip().lower()
        
        if not InputValidator.EMAIL_PATTERN.match(email) or len(email) > 255:
            raise ValidationError('Invalid email address')
        
        return email
    
    @staticmethod
    def validate_password(password, min_length=8):
        """
        Validate password strength
        
        Args:
            password (str): Password to validate
            min_length (int): Minimum password length
            
        Returns:
            str: The same password if valid
            
        Raises:
            ValidationError: If password doesn't meet requirements
        """
        if not password:
            raise ValidationError('Password is required')
        
        if len(password) < min_length:
            raise ValidationError(f'Password must be at least {min_length} characters')
        
        if len(password) > 128:
            raise ValidationError('Password is too long (max 128 characters)')
        
        # Check for character variety
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        
        if not (has_upper and has_lower and has_digit):
            raise ValidationError('Password must contain uppercase, lowercase, and numbers')
        
        return password
    
    @staticmethod
    def validate_secret_name(name):
        """
        Validate secret name
        
        Args:
            name (str): Secret name to validate
            
        Returns:
            str: Validated name
            
        Raises:
            ValidationError: If validation fails
        """
        if not name:
            raise ValidationError('Secret name is required')
        
        name = name.strip()
        
        if len(name) < 1 or len(name) > 255:
            raise ValidationError('Secret name must be 1-255 characters')
        
        if not InputValidator.NAME_PATTERN.match(name):
            raise ValidationError('Secret name contains invalid characters')
        
        return name
    
    @staticmethod
    def validate_secret_value(value):
        """
        Validate secret value (basic checks)
        
        Args:
            value (str): Secret value to validate
            
        Returns:
            str: Validated value
            
        Raises:
            ValidationError: If validation fails
        """
        if value is None or value == '':
            raise ValidationError('Secret value is required')
        
        if len(value) > 100000:  # 100KB limit
            raise ValidationError('Secret value is too large (max 100KB)')
        
        return value
    
    @staticmethod
    def validate_description(description):
        """
        Validate secret description
        
        Args:
            description (str): Description to validate
            
        Returns:
            str: Validated description (or empty string if None)
            
        Raises:
            ValidationError: If validation fails
        """
        if not description:
            return ''
        
        description = description.strip()
        
        if len(description) > 1000:
            raise ValidationError('Description is too long (max 1000 characters)')
        
        return description
    
    @staticmethod
    def validate_tags(tags):
        """
        Validate comma-separated tags
        
        Args:
            tags (str): Comma-separated tags
            
        Returns:
            str: Validated tags (comma-separated)
            
        Raises:
            ValidationError: If validation fails
        """
        if not tags:
            return ''
        
        tags = tags.strip()
        
        if len(tags) > 500:
            raise ValidationError('Tags are too long (max 500 characters)')
        
        # Split and validate each tag
        tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
        
        for tag in tag_list:
            if not InputValidator.TAG_PATTERN.match(tag):
                raise ValidationError(f'Invalid tag: {tag}')
        
        if len(tag_list) > 20:
            raise ValidationError('Too many tags (max 20)')
        
        return ','.join(tag_list)
    
    @staticmethod
    def validate_expiry_hours(hours):
        """
        Validate share expiry hours
        
        Args:
            hours (int): Hours until expiry
            
        Returns:
            int: Validated hours
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            hours = int(hours)
        except (ValueError, TypeError):
            raise ValidationError('Expiry time must be a number')
        
        if hours < 1 or hours > 8760:  # 1 hour to 1 year
            raise ValidationError('Expiry time must be between 1 hour and 1 year (8760 hours)')
        
        return hours
    
    @staticmethod
    def validate_access_limit(limit):
        """
        Validate share access limit
        
        Args:
            limit (int): Maximum accesses allowed
            
        Returns:
            int: Validated limit (or None if unlimited)
            
        Raises:
            ValidationError: If validation fails
        """
        if limit is None or limit == '' or limit == '0':
            return None  # Unlimited
        
        try:
            limit = int(limit)
        except (ValueError, TypeError):
            raise ValidationError('Access limit must be a number')
        
        if limit < 1 or limit > 10000:
            raise ValidationError('Access limit must be between 1 and 10000')
        
        return limit
    
    @staticmethod
    def validate_share_description(description):
        """
        Validate share link description
        
        Args:
            description (str): Description
            
        Returns:
            str: Validated description
            
        Raises:
            ValidationError: If validation fails
        """
        if not description:
            return ''
        
        description = description.strip()
        
        if len(description) > 500:
            raise ValidationError('Share description is too long (max 500 characters)')
        
        return description
    
    @staticmethod
    def validate_secret_type(secret_type):
        """
        Validate secret type
        
        Args:
            secret_type (str): Type of secret
            
        Returns:
            str: Validated secret type
            
        Raises:
            ValidationError: If validation fails
        """
        valid_types = ['password', 'api_key', 'token', 'other']
        
        if not secret_type:
            return 'other'  # Default type
        
        secret_type = secret_type.strip().lower()
        
        if secret_type not in valid_types:
            raise ValidationError(f'Invalid secret type. Must be one of: {", ".join(valid_types)}')
        
        return secret_type
    
    @staticmethod
    def sanitize_html(text):
        """
        Sanitize HTML to prevent XSS
        
        Args:
            text (str): Text to sanitize
            
        Returns:
            str: Sanitized text
        """
        if not text:
            return ''
        
        # Basic HTML escape
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        text = text.replace("'", '&#x27;')
        
        return text

"""
Secret management utilities
"""
from app.utilities.encryption import EncryptionManager
from flask import current_app


def encrypt_and_store_secret(user_id, secret_value, name, description='', 
                            tags='', secret_type='api_key', user_password=None):
    """
    Encrypt and create a new secret in the database
    
    Args:
        user_id (int): ID of the user storing the secret
        secret_value (str): The actual secret to encrypt
        name (str): Name/title of the secret
        description (str): Optional description
        tags (str): Comma-separated tags
        secret_type (str): Type of secret (api_key, password, token, etc.)
        user_password (str): Optional password for additional encryption layer
        
    Returns:
        Secret: The created secret object
    """
    from app.models import Secret  # Lazy import to avoid circular imports
    
    # Create encryption manager
    if user_password:
        # Use password-based encryption
        encryption_manager = EncryptionManager()
        encrypted_result = encryption_manager.encrypt_with_password(
            secret_value, 
            user_password
        )
        encrypted_data = encrypted_result['encrypted_data']
        encryption_salt = encrypted_result['salt']
    else:
        # Use master key encryption
        encryption_manager = EncryptionManager(
            current_app.config.get('ENCRYPTION_KEY', EncryptionManager.generate_key())
        )
        encrypted_data = encryption_manager.encrypt_secret(secret_value)
        encryption_salt = ''
    
    # Create secret object
    secret = Secret(
        user_id=user_id,
        name=name,
        description=description,
        tags=tags,
        encrypted_data=encrypted_data,
        encryption_salt=encryption_salt,
        secret_type=secret_type
    )
    
    return secret


def decrypt_secret(secret, user_password=None):
    """
    Decrypt a secret from the database
    
    Args:
        secret (Secret): The secret object to decrypt
        user_password (str): Password if secret was encrypted with password
        
    Returns:
        str: Decrypted secret value
        
    Raises:
        ValueError: If decryption fails
    """
    try:
        if user_password:
            # Decrypt with password
            decrypted = EncryptionManager.decrypt_with_password(
                secret.encrypted_data,
                user_password,
                secret.encryption_salt
            )
        else:
            # Decrypt with master key
            encryption_manager = EncryptionManager(
                current_app.config.get('ENCRYPTION_KEY', EncryptionManager.generate_key())
            )
            decrypted = encryption_manager.decrypt_secret(secret.encrypted_data)
        
        return decrypted
    except Exception as e:
        raise ValueError(f"Failed to decrypt secret: {str(e)}")


def validate_secret_input(name, secret_value):
    """
    Validate secret input
    
    Args:
        name (str): Secret name
        secret_value (str): The secret value
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not name or not name.strip():
        return False, "Secret name is required"
    
    if len(name) > 255:
        return False, "Secret name must be less than 255 characters"
    
    if not secret_value or not str(secret_value).strip():
        return False, "Secret value is required"
    
    if len(str(secret_value)) > 100000:  # 100KB limit
        return False, "Secret value is too large (max 100KB)"
    
    return True, None

"""
Encryption utilities for secure secrets management
"""
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import os
import base64


class EncryptionManager:
    """
    Manages encryption and decryption of secrets using Fernet symmetric encryption
    """
    
    def __init__(self, master_key=None):
        """
        Initialize the encryption manager
        
        Args:
            master_key (bytes): Master encryption key. If None, generates a new one.
        """
        if master_key is None:
            self.master_key = Fernet.generate_key()
        else:
            self.master_key = master_key
        
        self.cipher = Fernet(self.master_key)
    
    @staticmethod
    def generate_key():
        """
        Generate a new Fernet key
        
        Returns:
            bytes: A new encryption key
        """
        return Fernet.generate_key()
    
    @staticmethod
    def derive_key_from_password(password, salt=None):
        """
        Derive an encryption key from a password using PBKDF2HMAC
        
        Args:
            password (str): The password to derive from
            salt (bytes): Salt for key derivation. If None, generates a new one.
            
        Returns:
            tuple: (key, salt) both as bytes
        """
        if salt is None:
            salt = os.urandom(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key, salt
    
    def encrypt_secret(self, secret_data):
        """
        Encrypt secret data
        
        Args:
            secret_data (str): The data to encrypt
            
        Returns:
            str: Base64 encoded encrypted data
        """
        encrypted = self.cipher.encrypt(secret_data.encode())
        return base64.b64encode(encrypted).decode()
    
    def decrypt_secret(self, encrypted_data):
        """
        Decrypt secret data
        
        Args:
            encrypted_data (str): Base64 encoded encrypted data
            
        Returns:
            str: Decrypted data
            
        Raises:
            cryptography.fernet.InvalidToken: If decryption fails
        """
        try:
            decoded = base64.b64decode(encrypted_data)
            decrypted = self.cipher.decrypt(decoded)
            return decrypted.decode()
        except Exception as e:
            raise ValueError(f"Failed to decrypt secret: {str(e)}")
    
    def encrypt_with_password(self, secret_data, password):
        """
        Encrypt secret data with a password-derived key
        
        Args:
            secret_data (str): The data to encrypt
            password (str): The password to encrypt with
            
        Returns:
            dict: Contains 'encrypted_data', 'salt' (both base64 encoded)
        """
        key, salt = self.derive_key_from_password(password)
        cipher = Fernet(key)
        encrypted = cipher.encrypt(secret_data.encode())
        
        return {
            'encrypted_data': base64.b64encode(encrypted).decode(),
            'salt': base64.b64encode(salt).decode()
        }
    
    @staticmethod
    def decrypt_with_password(encrypted_data, password, salt):
        """
        Decrypt secret data with a password and salt
        
        Args:
            encrypted_data (str): Base64 encoded encrypted data
            password (str): The password to decrypt with
            salt (str): Base64 encoded salt used during encryption
            
        Returns:
            str: Decrypted data
            
        Raises:
            ValueError: If decryption fails
        """
        try:
            salt_bytes = base64.b64decode(salt)
            key, _ = EncryptionManager.derive_key_from_password(password, salt_bytes)
            cipher = Fernet(key)
            decoded = base64.b64decode(encrypted_data)
            decrypted = cipher.decrypt(decoded)
            return decrypted.decode()
        except Exception as e:
            raise ValueError(f"Failed to decrypt secret: {str(e)}")

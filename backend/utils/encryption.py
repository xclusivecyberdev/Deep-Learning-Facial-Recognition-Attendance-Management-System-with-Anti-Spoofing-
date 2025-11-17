"""
Encryption utilities for secure data storage
"""
import base64
import hashlib
from typing import Union
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
from cryptography.hazmat.backends import default_backend
from loguru import logger


class EncryptionManager:
    """
    Manages encryption and decryption of sensitive data
    Uses AES-256 encryption via Fernet
    """

    def __init__(self, encryption_key: str):
        """
        Initialize encryption manager

        Args:
            encryption_key: Base encryption key (will be derived using PBKDF2)
        """
        self.key = self._derive_key(encryption_key)
        self.cipher = Fernet(self.key)
        logger.info("Encryption manager initialized")

    def _derive_key(self, password: str, salt: bytes = b"attendance_salt") -> bytes:
        """
        Derive encryption key using PBKDF2

        Args:
            password: Base password
            salt: Salt for key derivation

        Returns:
            Derived key
        """
        kdf = PBKDF2(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend(),
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key

    def encrypt(self, data: Union[str, bytes]) -> str:
        """
        Encrypt data

        Args:
            data: Data to encrypt (string or bytes)

        Returns:
            Encrypted data as base64 string
        """
        try:
            if isinstance(data, str):
                data = data.encode("utf-8")

            encrypted = self.cipher.encrypt(data)
            return base64.b64encode(encrypted).decode("utf-8")

        except Exception as e:
            logger.error(f"Encryption error: {e}")
            raise

    def decrypt(self, encrypted_data: str) -> str:
        """
        Decrypt data

        Args:
            encrypted_data: Encrypted data as base64 string

        Returns:
            Decrypted data as string
        """
        try:
            encrypted_bytes = base64.b64decode(encrypted_data.encode("utf-8"))
            decrypted = self.cipher.decrypt(encrypted_bytes)
            return decrypted.decode("utf-8")

        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise

    def encrypt_bytes(self, data: bytes) -> bytes:
        """
        Encrypt bytes directly

        Args:
            data: Bytes to encrypt

        Returns:
            Encrypted bytes
        """
        try:
            return self.cipher.encrypt(data)
        except Exception as e:
            logger.error(f"Bytes encryption error: {e}")
            raise

    def decrypt_bytes(self, encrypted_data: bytes) -> bytes:
        """
        Decrypt bytes directly

        Args:
            encrypted_data: Encrypted bytes

        Returns:
            Decrypted bytes
        """
        try:
            return self.cipher.decrypt(encrypted_data)
        except Exception as e:
            logger.error(f"Bytes decryption error: {e}")
            raise

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash a password using SHA-256

        Args:
            password: Plain text password

        Returns:
            Hashed password
        """
        return hashlib.sha256(password.encode()).hexdigest()

    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """
        Verify a password against its hash

        Args:
            password: Plain text password
            hashed: Hashed password

        Returns:
            True if passwords match
        """
        return hashlib.sha256(password.encode()).hexdigest() == hashed

    @staticmethod
    def generate_key() -> str:
        """
        Generate a new encryption key

        Returns:
            Base64 encoded encryption key
        """
        return Fernet.generate_key().decode("utf-8")

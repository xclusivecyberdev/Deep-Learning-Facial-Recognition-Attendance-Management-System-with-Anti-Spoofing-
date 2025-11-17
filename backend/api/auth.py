"""
Authentication and Authorization Module
Implements JWT, MFA, and RBAC
"""
from datetime import datetime, timedelta
from typing import Optional, Dict
from jose import JWTError, jwt
from passlib.context import CryptContext
import pyotp
import qrcode
from io import BytesIO
import base64
from loguru import logger

from config.settings import settings


class AuthManager:
    """Handles authentication, JWT tokens, and MFA"""

    def __init__(self):
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.secret_key = settings.JWT_SECRET_KEY
        self.algorithm = settings.JWT_ALGORITHM
        self.access_token_expire = settings.ACCESS_TOKEN_EXPIRE_MINUTES
        self.refresh_token_expire = settings.REFRESH_TOKEN_EXPIRE_DAYS

    def hash_password(self, password: str) -> str:
        """Hash a password"""
        return self.pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return self.pwd_context.verify(plain_password, hashed_password)

    def create_access_token(
        self, data: Dict, expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create JWT access token

        Args:
            data: Data to encode in token
            expires_delta: Token expiration time

        Returns:
            Encoded JWT token
        """
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=self.access_token_expire
            )

        to_encode.update({"exp": expire, "type": "access"})

        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt

    def create_refresh_token(self, data: Dict) -> str:
        """Create JWT refresh token"""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire)

        to_encode.update({"exp": expire, "type": "refresh"})

        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt

    def verify_token(self, token: str) -> Optional[Dict]:
        """
        Verify and decode JWT token

        Args:
            token: JWT token

        Returns:
            Decoded token data or None
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError as e:
            logger.error(f"Token verification error: {e}")
            return None

    def generate_mfa_secret(self) -> str:
        """Generate MFA secret"""
        return pyotp.random_base32()

    def get_mfa_qr_code(self, secret: str, user_email: str) -> str:
        """
        Generate QR code for MFA setup

        Args:
            secret: MFA secret
            user_email: User email

        Returns:
            Base64 encoded QR code image
        """
        uri = pyotp.totp.TOTP(secret).provisioning_uri(
            name=user_email, issuer_name=settings.MFA_ISSUER
        )

        # Generate QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(uri)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")

        # Convert to base64
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        buffer.seek(0)

        img_str = base64.b64encode(buffer.getvalue()).decode()
        return f"data:image/png;base64,{img_str}"

    def verify_mfa_token(self, secret: str, token: str) -> bool:
        """
        Verify MFA token

        Args:
            secret: MFA secret
            token: 6-digit MFA token

        Returns:
            True if valid
        """
        totp = pyotp.TOTP(secret)
        return totp.verify(token, valid_window=1)

    def generate_api_key(self) -> str:
        """Generate API key for device authentication"""
        import secrets

        return secrets.token_urlsafe(32)


class RBACManager:
    """Role-Based Access Control Manager"""

    # Define role hierarchy (higher number = more permissions)
    ROLE_HIERARCHY = {
        "viewer": 1,
        "user": 2,
        "manager": 3,
        "admin": 4,
    }

    # Define permissions for each role
    ROLE_PERMISSIONS = {
        "viewer": [
            "view:attendance",
            "view:reports",
        ],
        "user": [
            "view:attendance",
            "view:reports",
            "view:profile",
            "update:profile",
        ],
        "manager": [
            "view:attendance",
            "view:reports",
            "view:profile",
            "update:profile",
            "view:users",
            "manage:department",
            "export:reports",
        ],
        "admin": [
            "view:attendance",
            "view:reports",
            "view:profile",
            "update:profile",
            "view:users",
            "manage:department",
            "export:reports",
            "manage:users",
            "manage:cameras",
            "manage:system",
            "view:audit_logs",
        ],
    }

    @classmethod
    def has_permission(cls, role: str, permission: str) -> bool:
        """
        Check if a role has a specific permission

        Args:
            role: User role
            permission: Required permission

        Returns:
            True if role has permission
        """
        if role not in cls.ROLE_PERMISSIONS:
            return False

        return permission in cls.ROLE_PERMISSIONS[role]

    @classmethod
    def has_role(cls, user_role: str, required_role: str) -> bool:
        """
        Check if user role meets or exceeds required role

        Args:
            user_role: User's current role
            required_role: Required role level

        Returns:
            True if user role is sufficient
        """
        user_level = cls.ROLE_HIERARCHY.get(user_role, 0)
        required_level = cls.ROLE_HIERARCHY.get(required_role, 0)

        return user_level >= required_level

    @classmethod
    def get_all_permissions(cls, role: str) -> list:
        """Get all permissions for a role"""
        return cls.ROLE_PERMISSIONS.get(role, [])


# Dependency for FastAPI endpoints
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Dict:
    """
    FastAPI dependency to get current authenticated user

    Args:
        credentials: HTTP Bearer credentials

    Returns:
        User data from token

    Raises:
        HTTPException if token is invalid
    """
    token = credentials.credentials
    auth_manager = AuthManager()

    payload = auth_manager.verify_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload


async def require_role(required_role: str):
    """
    FastAPI dependency to require a specific role

    Args:
        required_role: Required role level

    Returns:
        Dependency function
    """

    async def role_checker(current_user: Dict = Depends(get_current_user)) -> Dict:
        user_role = current_user.get("role", "viewer")

        if not RBACManager.has_role(user_role, required_role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {required_role}",
            )

        return current_user

    return role_checker


async def require_permission(required_permission: str):
    """
    FastAPI dependency to require a specific permission

    Args:
        required_permission: Required permission

    Returns:
        Dependency function
    """

    async def permission_checker(current_user: Dict = Depends(get_current_user)) -> Dict:
        user_role = current_user.get("role", "viewer")

        if not RBACManager.has_permission(user_role, required_permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required: {required_permission}",
            )

        return current_user

    return permission_checker

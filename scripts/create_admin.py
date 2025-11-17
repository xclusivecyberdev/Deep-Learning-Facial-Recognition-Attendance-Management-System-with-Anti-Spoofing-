#!/usr/bin/env python3
"""
Create Admin User Script
"""
import asyncio
import sys
from pathlib import Path
import getpass

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from loguru import logger

from config.settings import settings
from backend.models.database import User, UserRole
from backend.api.auth import AuthManager


async def create_admin():
    """Create an admin user"""
    try:
        logger.info("Admin User Creation")
        logger.info("=" * 50)

        # Get user input
        email = input("Enter admin email: ").strip()
        if not email:
            logger.error("Email is required")
            return

        full_name = input("Enter full name: ").strip()
        if not full_name:
            logger.error("Full name is required")
            return

        employee_id = input("Enter employee ID: ").strip()
        if not employee_id:
            logger.error("Employee ID is required")
            return

        password = getpass.getpass("Enter password: ")
        password_confirm = getpass.getpass("Confirm password: ")

        if password != password_confirm:
            logger.error("Passwords do not match")
            return

        if len(password) < 8:
            logger.error("Password must be at least 8 characters long")
            return

        # Create engine and session
        engine = create_engine(settings.DATABASE_URL)
        Session = sessionmaker(bind=engine)
        session = Session()

        # Check if user already exists
        existing_user = (
            session.query(User)
            .filter((User.email == email) | (User.employee_id == employee_id))
            .first()
        )

        if existing_user:
            logger.error(
                f"User with email '{email}' or employee ID '{employee_id}' already exists"
            )
            session.close()
            return

        # Hash password
        auth_manager = AuthManager()
        password_hash = auth_manager.hash_password(password)

        # Create admin user
        # Note: For admin user, we create a dummy embedding
        # In production, admin should also enroll their face
        admin_user = User(
            employee_id=employee_id,
            email=email,
            full_name=full_name,
            password_hash=password_hash,
            role=UserRole.ADMIN,
            is_active=True,
            embedding="ADMIN_DUMMY_EMBEDDING",  # Placeholder
            embedding_version="v1",
        )

        session.add(admin_user)
        session.commit()

        logger.info("✅ Admin user created successfully!")
        logger.info(f"\nCredentials:")
        logger.info(f"  Email: {email}")
        logger.info(f"  Employee ID: {employee_id}")
        logger.info(f"  Role: ADMIN")
        logger.info(
            f"\n⚠️  Important: This admin account has a placeholder face embedding."
        )
        logger.info(
            f"   Please enroll the admin's face through the web interface for attendance tracking."
        )

        session.close()
        engine.dispose()

    except Exception as e:
        logger.error(f"❌ Failed to create admin user: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(create_admin())

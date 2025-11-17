#!/usr/bin/env python3
"""
Database Initialization Script
Creates all necessary tables and initial data
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from loguru import logger

from config.settings import settings
from backend.models.database import Base, User, Department, SystemConfig
from backend.api.auth import AuthManager


async def init_database():
    """Initialize database with tables and initial data"""
    try:
        logger.info("Starting database initialization...")

        # Create engine
        engine = create_engine(settings.DATABASE_URL)

        # Create all tables
        logger.info("Creating database tables...")
        Base.metadata.create_all(bind=engine)
        logger.info("✓ Tables created successfully")

        # Create session
        from sqlalchemy.orm import sessionmaker

        Session = sessionmaker(bind=engine)
        session = Session()

        # Create default department
        logger.info("Creating default department...")
        default_dept = Department(
            name="General",
            code="GEN",
            description="Default department for all users",
            work_start_time="09:00",
            work_end_time="17:00",
            grace_period_minutes=15,
        )
        session.add(default_dept)
        session.commit()
        logger.info("✓ Default department created")

        # Create initial system configurations
        logger.info("Creating system configurations...")
        configs = [
            SystemConfig(
                key="system_initialized",
                value="true",
                value_type="bool",
                description="System initialization flag",
            ),
            SystemConfig(
                key="min_recognition_threshold",
                value="0.6",
                value_type="float",
                description="Minimum face recognition threshold",
            ),
            SystemConfig(
                key="liveness_enabled",
                value="true",
                value_type="bool",
                description="Enable liveness detection",
            ),
            SystemConfig(
                key="max_enrollment_images",
                value="5",
                value_type="int",
                description="Maximum images required for enrollment",
            ),
        ]

        for config in configs:
            session.add(config)

        session.commit()
        logger.info("✓ System configurations created")

        session.close()
        engine.dispose()

        logger.info("✅ Database initialization completed successfully!")
        logger.info("\nNext steps:")
        logger.info("1. Run 'python scripts/create_admin.py' to create an admin user")
        logger.info("2. Configure cameras in config/cameras.yaml")
        logger.info("3. Start the backend: uvicorn backend.main:app")

    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(init_database())

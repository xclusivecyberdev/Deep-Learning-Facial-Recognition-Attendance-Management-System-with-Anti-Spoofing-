"""
Database models for the attendance system
"""
from datetime import datetime
from enum import Enum
from typing import Optional, List
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Text,
    JSON,
    Enum as SQLEnum,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class UserRole(str, Enum):
    """User role enumeration"""

    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"
    VIEWER = "viewer"


class AttendanceStatus(str, Enum):
    """Attendance status enumeration"""

    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    EARLY_LEAVE = "early_leave"


class AlertType(str, Enum):
    """Alert type enumeration"""

    UNKNOWN_PERSON = "unknown_person"
    SPOOFING_ATTEMPT = "spoofing_attempt"
    CAMERA_OFFLINE = "camera_offline"
    HIGH_FAILURE_RATE = "high_failure_rate"
    SYSTEM_ERROR = "system_error"


class User(Base):
    """User model for enrolled individuals"""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    department = Column(String(100), index=True)
    designation = Column(String(100))
    phone = Column(String(20))

    # Face embedding (encrypted)
    embedding = Column(Text, nullable=False)
    embedding_version = Column(String(20), default="v1")

    # Authentication
    password_hash = Column(String(255))
    role = Column(SQLEnum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)

    # MFA
    mfa_enabled = Column(Boolean, default=False)
    mfa_secret = Column(String(32))

    # Metadata
    profile_image = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime)

    # Relationships
    attendance_records = relationship("AttendanceLog", back_populates="user")
    devices = relationship("Device", back_populates="registered_by_user")


class Department(Base):
    """Department/Group model"""

    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    code = Column(String(20), unique=True)
    description = Column(Text)
    parent_id = Column(Integer, ForeignKey("departments.id"))

    # Work schedule
    work_start_time = Column(String(5), default="09:00")  # HH:MM
    work_end_time = Column(String(5), default="17:00")
    grace_period_minutes = Column(Integer, default=15)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Self-referential relationship
    parent = relationship("Department", remote_side=[id])


class Camera(Base):
    """Camera/Device model"""

    __tablename__ = "cameras"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    camera_id = Column(String(50), unique=True, index=True)

    # Connection details
    url = Column(String(500))  # RTSP/HTTP URL or device index
    location = Column(String(200))
    building = Column(String(100))
    floor = Column(String(20))

    # Configuration
    detection_threshold = Column(Float, default=0.85)
    recognition_threshold = Column(Float, default=0.6)
    liveness_required = Column(Boolean, default=True)
    fps = Column(Integer, default=30)

    # Status
    is_active = Column(Boolean, default=True)
    is_online = Column(Boolean, default=False)
    last_heartbeat = Column(DateTime)

    # Device registration
    api_key = Column(String(64), unique=True)
    registered_by = Column(Integer, ForeignKey("users.id"))
    registered_at = Column(DateTime, default=datetime.utcnow)

    # Metadata
    metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    registered_by_user = relationship("User", back_populates="devices")
    attendance_logs = relationship("AttendanceLog", back_populates="camera")


class AttendanceLog(Base):
    """Attendance log model"""

    __tablename__ = "attendance_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    camera_id = Column(Integer, ForeignKey("cameras.id"), index=True)

    # Attendance details
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    date = Column(String(10), index=True)  # YYYY-MM-DD for easy querying
    status = Column(SQLEnum(AttendanceStatus), default=AttendanceStatus.PRESENT)

    # Recognition details
    confidence = Column(Float)
    is_live = Column(Boolean)
    liveness_score = Column(Float)

    # Location
    location = Column(String(200))
    latitude = Column(Float)
    longitude = Column(Float)

    # Snapshot
    snapshot_path = Column(String(500))

    # Metadata
    metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="attendance_records")
    camera = relationship("Camera", back_populates="attendance_logs")


class Alert(Base):
    """Alert/Notification model"""

    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(SQLEnum(AlertType), nullable=False, index=True)
    severity = Column(String(20), default="medium")  # low, medium, high, critical

    # Alert details
    title = Column(String(200), nullable=False)
    message = Column(Text)
    camera_id = Column(Integer, ForeignKey("cameras.id"))

    # Status
    is_read = Column(Boolean, default=False)
    is_resolved = Column(Boolean, default=False)
    resolved_by = Column(Integer, ForeignKey("users.id"))
    resolved_at = Column(DateTime)

    # Metadata
    metadata = Column(JSON)
    snapshot_path = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class AuditLog(Base):
    """Audit log for tracking all system actions"""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)

    # Action details
    action = Column(String(100), nullable=False, index=True)
    resource = Column(String(100))
    resource_id = Column(String(50))

    # Request details
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    endpoint = Column(String(200))
    method = Column(String(10))

    # Result
    success = Column(Boolean, default=True)
    error_message = Column(Text)

    # Metadata
    metadata = Column(JSON)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class Device(Base):
    """Registered devices for API access"""

    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    device_name = Column(String(100), nullable=False)
    device_type = Column(String(50))  # camera, kiosk, mobile, etc.

    # Authentication
    api_key = Column(String(64), unique=True, index=True)
    device_id = Column(String(100), unique=True)

    # Status
    is_active = Column(Boolean, default=True)
    last_active = Column(DateTime)

    # Registration
    registered_by = Column(Integer, ForeignKey("users.id"))
    registered_at = Column(DateTime, default=datetime.utcnow)

    # Metadata
    metadata = Column(JSON)

    # Relationships
    registered_by_user = relationship("User", back_populates="devices")


class SystemConfig(Base):
    """System configuration key-value store"""

    __tablename__ = "system_config"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text)
    value_type = Column(String(20), default="string")  # string, int, float, bool, json
    description = Column(Text)
    is_sensitive = Column(Boolean, default=False)
    updated_by = Column(Integer, ForeignKey("users.id"))
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

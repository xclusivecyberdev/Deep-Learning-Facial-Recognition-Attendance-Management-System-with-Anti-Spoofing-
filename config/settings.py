"""
Application configuration settings
"""
import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    APP_NAME: str = "Facial Recognition Attendance System"
    APP_ENV: str = "production"
    DEBUG: bool = False
    SECRET_KEY: str
    API_VERSION: str = "v1"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4
    RELOAD: bool = False

    # Database
    DATABASE_URL: str
    MONGODB_URL: str
    REDIS_URL: str

    # Security
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ENCRYPTION_KEY: str

    # MFA
    MFA_ENABLED: bool = True
    MFA_ISSUER: str = "AttendanceSystem"

    # Face Detection
    FACE_DETECTION_MODEL: str = "retinaface"
    FACE_DETECTION_THRESHOLD: float = 0.85
    MIN_FACE_SIZE: int = 40
    MAX_FACES_PER_FRAME: int = 10

    # Face Recognition
    FACE_RECOGNITION_MODEL: str = "arcface"
    RECOGNITION_THRESHOLD: float = 0.6
    EMBEDDING_SIZE: int = 512
    USE_GPU: bool = True
    GPU_DEVICE: int = 0

    # Anti-Spoofing
    ANTISPOOFING_ENABLED: bool = True
    PASSIVE_LIVENESS_THRESHOLD: float = 0.8
    ACTIVE_LIVENESS_ENABLED: bool = True
    BLINK_DETECTION_ENABLED: bool = True
    HEAD_MOVEMENT_ENABLED: bool = True
    MAX_SPOOFING_ATTEMPTS: int = 3

    # Video Processing
    VIDEO_FPS: int = 30
    VIDEO_RESOLUTION: str = "1280x720"
    VIDEO_BUFFER_SIZE: int = 10
    STREAM_RECONNECT_DELAY: int = 5

    # Storage
    UPLOAD_DIR: str = "./data/uploads"
    EMBEDDING_DIR: str = "./data/embeddings"
    LOG_DIR: str = "./data/logs"
    MODEL_DIR: str = "./ml_training/models"

    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAIL_FROM: str = "noreply@attendance.com"

    # Alerts
    ALERT_UNKNOWN_PERSON: bool = True
    ALERT_SPOOFING_ATTEMPT: bool = True
    ALERT_CAMERA_OFFLINE: bool = True
    ALERT_EMAIL_ENABLED: bool = True
    ALERT_TELEGRAM_ENABLED: bool = False
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_CHAT_ID: Optional[str] = None

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 100
    RATE_LIMIT_PER_HOUR: int = 1000

    # Monitoring
    SENTRY_DSN: Optional[str] = None
    PROMETHEUS_ENABLED: bool = True
    LOG_LEVEL: str = "INFO"

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8000"
    CORS_ALLOW_CREDENTIALS: bool = True

    # Data Retention
    ATTENDANCE_LOG_RETENTION_DAYS: int = 365
    AUDIT_LOG_RETENTION_DAYS: int = 730
    VIDEO_SNAPSHOT_RETENTION_DAYS: int = 30

    @property
    def cors_origins_list(self) -> List[str]:
        """Get CORS origins as a list"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    @property
    def video_width(self) -> int:
        """Get video width from resolution string"""
        return int(self.VIDEO_RESOLUTION.split("x")[0])

    @property
    def video_height(self) -> int:
        """Get video height from resolution string"""
        return int(self.VIDEO_RESOLUTION.split("x")[1])

    def ensure_directories(self):
        """Create necessary directories if they don't exist"""
        for directory in [
            self.UPLOAD_DIR,
            self.EMBEDDING_DIR,
            self.LOG_DIR,
            self.MODEL_DIR,
        ]:
            Path(directory).mkdir(parents=True, exist_ok=True)

    class Config:
        env_file = "config/.env"
        case_sensitive = True


# Global settings instance
settings = Settings()
settings.ensure_directories()

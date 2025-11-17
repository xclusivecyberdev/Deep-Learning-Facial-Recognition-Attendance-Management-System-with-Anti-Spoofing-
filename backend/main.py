"""
Main FastAPI Application
"""
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from loguru import logger
import sys

from config.settings import settings
from backend.api import routes


# Configure logging
logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    level=settings.LOG_LEVEL,
)
logger.add(
    f"{settings.LOG_DIR}/app.log",
    rotation="500 MB",
    retention="30 days",
    level=settings.LOG_LEVEL,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting Facial Recognition Attendance System...")
    logger.info(f"Environment: {settings.APP_ENV}")
    logger.info(f"Debug mode: {settings.DEBUG}")

    # Initialize services here
    # - Load ML models
    # - Connect to databases
    # - Start background workers

    yield

    # Shutdown
    logger.info("Shutting down...")
    # Cleanup resources here


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="Production-grade Facial Recognition Attendance Management System",
    version=settings.API_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.API_VERSION,
        "environment": settings.APP_ENV,
    }


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Facial Recognition Attendance Management System API",
        "version": settings.API_VERSION,
        "docs": "/docs",
        "health": "/health",
    }


# Include routers (to be created)
# app.include_router(routes.auth_router, prefix="/api/v1/auth", tags=["Authentication"])
# app.include_router(routes.users_router, prefix="/api/v1/users", tags=["Users"])
# app.include_router(routes.attendance_router, prefix="/api/v1/attendance", tags=["Attendance"])
# app.include_router(routes.cameras_router, prefix="/api/v1/cameras", tags=["Cameras"])
# app.include_router(routes.reports_router, prefix="/api/v1/reports", tags=["Reports"])
# app.include_router(routes.admin_router, prefix="/api/v1/admin", tags=["Admin"])


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Handle all unhandled exceptions"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.RELOAD,
        workers=settings.WORKERS if not settings.RELOAD else 1,
    )

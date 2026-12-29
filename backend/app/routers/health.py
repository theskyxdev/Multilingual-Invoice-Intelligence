"""
Health check endpoint for monitoring API availability.
"""
from fastapi import APIRouter
from datetime import datetime, timezone
from ..config import settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def health_check():
    """Return API health status and version information."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
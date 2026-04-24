from __future__ import annotations

from fastapi import APIRouter

from api.config import settings


router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", summary="Health check")
def health() -> dict:
    """Return service status and backend metadata."""
    return {
        "status": "ok",
        "backend": settings.backend_name,
        "version": settings.version,
    }

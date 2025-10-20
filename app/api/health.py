"""Health check API endpoints."""

from fastapi import APIRouter, HTTPException
import structlog
from datetime import datetime
from typing import Dict, Any
from sqlalchemy import text

from app.database import engine, get_redis
from app.vector_store import vector_store
from app.config import settings

logger = structlog.get_logger()

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/")
async def health_check():
    """Comprehensive health check."""
    try:
        # Test database connection
        db_status = "disconnected"
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
                db_status = "connected"
        except Exception as e:
            logger.error("Database connection failed", error=str(e))
        
        # Test Redis connection
        redis_status = "disconnected"
        try:
            redis_client = get_redis()
            redis_client.ping()
            redis_status = "connected"
        except Exception as e:
            logger.error("Redis connection failed", error=str(e))
        
        # Test vector store
        vector_status = "disconnected"
        vector_count = 0
        try:
            vector_count = vector_store.get_vector_count()
            vector_status = "connected"
        except Exception as e:
            logger.error("Vector store connection failed", error=str(e))
        
        # Determine overall status
        overall_status = "healthy"
        if db_status != "connected" or redis_status != "connected" or vector_status != "connected":
            overall_status = "unhealthy"
        
        return {
            "status": overall_status,
            "timestamp": datetime.utcnow().isoformat(),
            "services": {
                "database": db_status,
                "redis": redis_status,
                "vector_db": vector_status
            },
            "version": settings.app_version,
            "vector_count": vector_count
        }
        
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        raise HTTPException(status_code=500, detail="Health check failed")


@router.get("/ready")
async def readiness_check():
    """Readiness check for Kubernetes."""
    try:
        # Check if all services are ready
        db_ready = False
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
                db_ready = True
        except Exception:
            pass
        
        redis_ready = False
        try:
            redis_client = get_redis()
            redis_client.ping()
            redis_ready = True
        except Exception:
            pass
        
        vector_ready = False
        try:
            vector_store.get_vector_count()
            vector_ready = True
        except Exception:
            pass
        
        if db_ready and redis_ready and vector_ready:
            return {"status": "ready"}
        else:
            raise HTTPException(status_code=503, detail="Service not ready")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Readiness check failed", error=str(e))
        raise HTTPException(status_code=503, detail="Service not ready")


@router.get("/live")
async def liveness_check():
    """Liveness check for Kubernetes."""
    return {"status": "alive", "timestamp": datetime.utcnow().isoformat()}
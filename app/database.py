"""Database configuration and session management."""

from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
import redis
from typing import Generator
import structlog

from app.config import settings

logger = structlog.get_logger()

# SQLAlchemy setup
engine = create_engine(
    settings.database_url,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_pre_ping=True,
    echo=settings.debug
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Redis setup
redis_client = redis.from_url(
    settings.redis_url,
    password=settings.redis_password,
    db=settings.redis_db,
    decode_responses=True
)


def get_db() -> Generator[Session, None, None]:
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error("Database session error", error=str(e))
        db.rollback()
        raise
    finally:
        db.close()


def get_redis() -> redis.Redis:
    """Get Redis client."""
    return redis_client


def test_connections():
    """Test database and Redis connections."""
    try:
        # Test database connection
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        logger.info("Database connection successful")
        
        # Test Redis connection
        redis_client.ping()
        logger.info("Redis connection successful")
        
        return True
    except Exception as e:
        logger.error("Connection test failed", error=str(e))
        return False

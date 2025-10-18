#!/usr/bin/env python3
"""Database migration script."""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.database import Base, engine
from app.models import URL, DocumentChunk, QueryLog
from app.config import settings
import structlog

logger = structlog.get_logger()


def create_database():
    """Create database if it doesn't exist."""
    try:
        # Parse database URL to get connection details
        from urllib.parse import urlparse
        parsed = urlparse(settings.database_url)
        
        # Connect to postgres database to create the target database
        postgres_url = f"postgresql://{parsed.username}:{parsed.password}@{parsed.hostname}:{parsed.port}/postgres"
        postgres_engine = create_engine(postgres_url)
        
        with postgres_engine.connect() as conn:
            conn.execute(text("COMMIT"))  # End any transaction
            conn.execute(text(f"CREATE DATABASE {parsed.path[1:]}"))
            logger.info(f"Created database: {parsed.path[1:]}")
        
        postgres_engine.dispose()
        
    except Exception as e:
        if "already exists" in str(e):
            logger.info("Database already exists")
        else:
            logger.error(f"Failed to create database: {e}")
            raise


def run_migrations():
    """Run database migrations."""
    try:
        logger.info("Creating database tables...")
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        logger.info("Database tables created successfully")
        
        # Verify tables were created
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
            """))
            
            tables = [row[0] for row in result]
            logger.info(f"Created tables: {tables}")
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise


def main():
    """Main migration function."""
    try:
        logger.info("Starting database migration...")
        
        # Create database if needed
        create_database()
        
        # Run migrations
        run_migrations()
        
        logger.info("Database migration completed successfully")
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

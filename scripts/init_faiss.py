#!/usr/bin/env python3
"""Initialize FAISS index script."""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.vector_store import vector_store
from app.config import settings
import structlog

logger = structlog.get_logger()


def initialize_faiss():
    """Initialize FAISS index."""
    try:
        logger.info("Initializing FAISS index...")
        
        # Create data directory if it doesn't exist
        os.makedirs(settings.faiss_index_path, exist_ok=True)
        
        # Initialize vector store (this will create the index if it doesn't exist)
        vector_count = vector_store.get_vector_count()
        
        logger.info(f"FAISS index initialized with {vector_count} vectors")
        
        # Get statistics
        stats = vector_store.get_stats()
        logger.info(f"Vector store stats: {stats}")
        
    except Exception as e:
        logger.error(f"Failed to initialize FAISS index: {e}")
        raise


def main():
    """Main initialization function."""
    try:
        logger.info("Starting FAISS initialization...")
        initialize_faiss()
        logger.info("FAISS initialization completed successfully")
        
    except Exception as e:
        logger.error(f"FAISS initialization failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

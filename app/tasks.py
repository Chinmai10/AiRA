"""Background tasks for URL processing and embedding generation."""

import asyncio
import time
from typing import Dict, Any, List, Optional
from celery import Task
import structlog

from app.worker import celery_app
from app.services.web_scraper import WebScraper
from app.services.embedding_service import EmbeddingService
from app.services.text_processor import TextProcessor
from app.vector_store import vector_store
from app.database import get_db
from app.models import URL, DocumentChunk
from sqlalchemy.orm import Session

logger = structlog.get_logger()


class CallbackTask(Task):
    """Base task class with error handling."""
    
    def on_success(self, retval, task_id, args, kwargs):
        """Task success callback."""
        logger.info("Task completed successfully", 
                   task_id=task_id, 
                   task_name=self.name)
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Task failure callback."""
        logger.error("Task failed", 
                    task_id=task_id, 
                    task_name=self.name,
                    error=str(exc),
                    traceback=str(einfo))


@celery_app.task(bind=True, base=CallbackTask, name="app.tasks.process_url")
def process_url_task(self, url: str, job_id: str, metadata: Dict[str, Any] = None):
    """Process a URL and extract content."""
    logger.info("Starting URL processing", url=url, job_id=job_id)
    
    try:
        # Update URL status to processing
        db = next(get_db())
        url_record = db.query(URL).filter(URL.url == url).first()
        if not url_record:
            logger.error("URL record not found", url=url)
            return {"status": "failed", "error": "URL record not found"}
        
        url_record.status = "processing"
        url_record.updated_at = time.time()
        db.commit()
        
        # Initialize services
        scraper = WebScraper()
        text_processor = TextProcessor()
        
        # Scrape content
        logger.info("Scraping URL content", url=url)
        scraped_content = scraper.scrape_url(url)
        
        if not scraped_content:
            url_record.status = "failed"
            url_record.error_message = "Failed to scrape content"
            db.commit()
            db.close()
            return {"status": "failed", "error": "Failed to scrape content"}
        
        # Process text into chunks
        logger.info("Processing text into chunks", url=url)
        chunks = text_processor.chunk_text(
            scraped_content["content"], 
            chunk_size=1000, 
            chunk_overlap=200
        )
        
        if not chunks:
            url_record.status = "failed"
            url_record.error_message = "No content chunks generated"
            db.commit()
            db.close()
            return {"status": "failed", "error": "No content chunks generated"}
        
        # Store chunks in database
        chunk_records = []
        for i, chunk_content in enumerate(chunks):
            chunk_record = DocumentChunk(
                url_id=url_record.id,
                chunk_index=i,
                content=chunk_content,
                embedding_id=f"{job_id}_{i}",  # Temporary ID
                metadata={
                    "title": scraped_content.get("title", ""),
                    "url": url,
                    "chunk_size": len(chunk_content)
                }
            )
            chunk_records.append(chunk_record)
            db.add(chunk_record)
        
        db.commit()
        
        # Queue embedding generation
        embedding_task = generate_embeddings_task.delay(
            job_id=job_id,
            url_id=url_record.id,
            chunk_contents=[chunk.content for chunk in chunk_records]
        )
        
        logger.info("URL processing completed", 
                   url=url, 
                   chunks_created=len(chunks),
                   embedding_task_id=embedding_task.id)
        
        db.close()
        return {
            "status": "success",
            "chunks_created": len(chunks),
            "embedding_task_id": embedding_task.id
        }
        
    except Exception as e:
        logger.error("URL processing failed", url=url, error=str(e))
        
        # Update URL status to failed
        try:
            db = next(get_db())
            url_record = db.query(URL).filter(URL.url == url).first()
            if url_record:
                url_record.status = "failed"
                url_record.error_message = str(e)
                db.commit()
            db.close()
        except Exception as db_error:
            logger.error("Failed to update URL status", error=str(db_error))
        
        return {"status": "failed", "error": str(e)}


@celery_app.task(bind=True, base=CallbackTask, name="app.tasks.generate_embeddings")
def generate_embeddings_task(self, job_id: str, url_id: int, chunk_contents: List[str]):
    """Generate embeddings for text chunks."""
    logger.info("Starting embedding generation", job_id=job_id, chunks_count=len(chunk_contents))
    
    try:
        # Initialize embedding service
        embedding_service = EmbeddingService()
        
        # Generate embeddings
        logger.info("Generating embeddings", chunks_count=len(chunk_contents))
        embeddings = embedding_service.generate_embeddings(chunk_contents)
        
        if not embeddings:
            logger.error("Failed to generate embeddings", job_id=job_id)
            return {"status": "failed", "error": "Failed to generate embeddings"}
        
        # Prepare data for vector store
        chunk_ids = [f"{job_id}_{i}" for i in range(len(chunk_contents))]
        chunk_metadata = [
            {
                "url_id": url_id,
                "chunk_index": i,
                "content": content[:100] + "..." if len(content) > 100 else content
            }
            for i, content in enumerate(chunk_contents)
        ]
        
        # Add to vector store
        logger.info("Adding embeddings to vector store", embeddings_count=len(embeddings))
        success = vector_store.add_vectors(embeddings, chunk_ids, chunk_metadata)
        
        if not success:
            logger.error("Failed to add embeddings to vector store", job_id=job_id)
            return {"status": "failed", "error": "Failed to add embeddings to vector store"}
        
        # Update database records with final embedding IDs
        db = next(get_db())
        url_record = db.query(URL).filter(URL.id == url_id).first()
        if url_record:
            url_record.status = "completed"
            url_record.processed_at = time.time()
            db.commit()
        
        # Update chunk records with embedding IDs
        chunk_records = db.query(DocumentChunk).filter(DocumentChunk.url_id == url_id).all()
        for i, chunk_record in enumerate(chunk_records):
            chunk_record.embedding_id = chunk_ids[i]
        
        db.commit()
        db.close()
        
        logger.info("Embedding generation completed", 
                   job_id=job_id, 
                   embeddings_created=len(embeddings))
        
        return {
            "status": "success",
            "embeddings_created": len(embeddings),
            "vector_count": vector_store.get_vector_count()
        }
        
    except Exception as e:
        logger.error("Embedding generation failed", job_id=job_id, error=str(e))
        
        # Update URL status to failed
        try:
            db = next(get_db())
            url_record = db.query(URL).filter(URL.id == url_id).first()
            if url_record:
                url_record.status = "failed"
                url_record.error_message = f"Embedding generation failed: {str(e)}"
                db.commit()
            db.close()
        except Exception as db_error:
            logger.error("Failed to update URL status", error=str(db_error))
        
        return {"status": "failed", "error": str(e)}

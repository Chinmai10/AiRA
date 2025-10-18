"""Ingestion API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import structlog
import uuid
from datetime import datetime, timedelta
from typing import List

from app.database import get_db
from app.models import URL
from app.schemas import URLIngestRequest, URLIngestResponse, IngestionStatusResponse, URLInfo
from app.tasks import process_url_task
from app.worker import create_task_id

logger = structlog.get_logger()

router = APIRouter(prefix="/ingest", tags=["ingestion"])


@router.post("/url", response_model=URLIngestResponse)
async def ingest_url(
    request: URLIngestRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Submit a URL for asynchronous processing."""
    try:
        # Check if URL already exists
        existing_url = db.query(URL).filter(URL.url == str(request.url)).first()
        
        if existing_url:
            if existing_url.status == "completed":
                raise HTTPException(
                    status_code=409,
                    detail="URL has already been processed successfully"
                )
            elif existing_url.status in ["pending", "processing"]:
                raise HTTPException(
                    status_code=409,
                    detail="URL is already being processed"
                )
            else:  # failed status
                # Reset for retry
                existing_url.status = "pending"
                existing_url.error_message = None
                existing_url.updated_at = datetime.utcnow()
        else:
            # Create new URL record
            existing_url = URL(
                url=str(request.url),
                status="pending",
                metadata=request.metadata or {}
            )
            db.add(existing_url)
        
        db.commit()
        db.refresh(existing_url)
        
        # Create job ID and queue processing task
        job_id = create_task_id()
        
        # Queue the processing task
        task = process_url_task.delay(
            url=str(request.url),
            job_id=job_id,
            metadata=request.metadata
        )
        
        # Update URL record with task ID
        existing_url.metadata = {
            **(existing_url.metadata or {}),
            "job_id": job_id,
            "task_id": task.id
        }
        db.commit()
        
        # Calculate estimated completion time
        estimated_completion = datetime.utcnow() + timedelta(minutes=5)
        
        logger.info("URL queued for processing", 
                   url=str(request.url), 
                   job_id=job_id,
                   task_id=task.id)
        
        return URLIngestResponse(
            job_id=job_id,
            status="accepted",
            message="URL queued for processing",
            estimated_completion=estimated_completion
        )
        
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="URL already exists")
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Failed to queue URL for processing", 
                    url=str(request.url), 
                    error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/status/{job_id}", response_model=IngestionStatusResponse)
async def get_ingestion_status(job_id: str, db: Session = Depends(get_db)):
    """Get the status of an ingestion job."""
    try:
        # Find URL by job ID
        url_record = db.query(URL).filter(
            URL.metadata["job_id"].astext == job_id
        ).first()
        
        if not url_record:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Calculate progress based on status
        progress_map = {
            "pending": 10,
            "processing": 50,
            "completed": 100,
            "failed": 0
        }
        
        progress = progress_map.get(url_record.status, 0)
        
        # Get chunk count if completed
        chunks_created = None
        if url_record.status == "completed":
            chunks_created = len(url_record.chunks)
        
        # Calculate processing time
        processing_time = None
        if url_record.processed_at and url_record.created_at:
            processing_time = (url_record.processed_at - url_record.created_at).total_seconds()
        
        return IngestionStatusResponse(
            job_id=job_id,
            status=url_record.status,
            progress=progress,
            chunks_created=chunks_created,
            processing_time=processing_time,
            error_message=url_record.error_message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get ingestion status", job_id=job_id, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/urls", response_model=List[URLInfo])
async def list_urls(
    status: str = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """List URLs with optional filtering."""
    try:
        query = db.query(URL)
        
        if status:
            query = query.filter(URL.status == status)
        
        urls = query.order_by(URL.created_at.desc()).offset(offset).limit(limit).all()
        
        return [
            URLInfo(
                id=url.id,
                url=url.url,
                status=url.status,
                created_at=url.created_at,
                updated_at=url.updated_at,
                processed_at=url.processed_at,
                error_message=url.error_message,
                metadata=url.metadata or {}
            )
            for url in urls
        ]
        
    except Exception as e:
        logger.error("Failed to list URLs", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/url/{url_id}")
async def delete_url(url_id: int, db: Session = Depends(get_db)):
    """Delete a URL and its associated data."""
    try:
        url_record = db.query(URL).filter(URL.id == url_id).first()
        
        if not url_record:
            raise HTTPException(status_code=404, detail="URL not found")
        
        # Delete associated chunks (cascade will handle this)
        db.delete(url_record)
        db.commit()
        
        logger.info("URL deleted", url_id=url_id, url=url_record.url)
        
        return {"message": "URL deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Failed to delete URL", url_id=url_id, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")

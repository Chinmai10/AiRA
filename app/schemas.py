"""Pydantic schemas for API requests and responses."""

from pydantic import BaseModel, HttpUrl, Field
from typing import List, Dict, Any, Optional
from datetime import datetime


class URLIngestRequest(BaseModel):
    """Request schema for URL ingestion."""
    url: HttpUrl = Field(..., description="URL to ingest")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")


class URLIngestResponse(BaseModel):
    """Response schema for URL ingestion."""
    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Job status")
    message: str = Field(..., description="Status message")
    estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")


class IngestionStatusResponse(BaseModel):
    """Response schema for ingestion status."""
    job_id: str = Field(..., description="Job identifier")
    status: str = Field(..., description="Current status")
    progress: int = Field(..., description="Progress percentage")
    chunks_created: Optional[int] = Field(None, description="Number of chunks created")
    processing_time: Optional[float] = Field(None, description="Processing time in seconds")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class QueryRequest(BaseModel):
    """Request schema for querying."""
    query: str = Field(..., description="Query text", min_length=1, max_length=1000)
    max_results: int = Field(5, description="Maximum number of results", ge=1, le=20)
    similarity_threshold: float = Field(0.7, description="Similarity threshold", ge=0.0, le=1.0)


class SourceInfo(BaseModel):
    """Source information schema."""
    url: str = Field(..., description="Source URL")
    title: str = Field(..., description="Source title")
    chunk_content: str = Field(..., description="Chunk content")
    similarity_score: float = Field(..., description="Similarity score")
    chunk_index: int = Field(..., description="Chunk index")
    scraped_at: Optional[datetime] = Field(None, description="When content was scraped")


class QueryResponse(BaseModel):
    """Response schema for querying."""
    answer: str = Field(..., description="Generated answer")
    sources: List[SourceInfo] = Field(..., description="Source documents")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    total_chunks_searched: int = Field(..., description="Total chunks in vector store")
    similar_chunks_found: Optional[int] = Field(None, description="Number of similar chunks found")
    relevant_chunks_used: Optional[int] = Field(None, description="Number of relevant chunks used")


class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str = Field(..., description="Overall status")
    timestamp: datetime = Field(..., description="Check timestamp")
    services: Dict[str, str] = Field(..., description="Individual service status")


class URLInfo(BaseModel):
    """URL information schema."""
    id: int
    url: str
    status: str
    created_at: datetime
    updated_at: datetime
    processed_at: Optional[datetime]
    error_message: Optional[str]
    metadata: Dict[str, Any]


class VectorStoreStats(BaseModel):
    """Vector store statistics schema."""
    total_vectors: int = Field(..., description="Total number of vectors")
    dimension: int = Field(..., description="Vector dimension")
    index_type: str = Field(..., description="Index type")
    metadata_count: int = Field(..., description="Number of metadata entries")
    index_size_mb: float = Field(..., description="Index size in MB")


class ErrorResponse(BaseModel):
    """Error response schema."""
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")

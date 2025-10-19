"""Database models for the RAG engine."""

from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, ForeignKey, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class URL(Base):
    """Model for tracking URLs and their ingestion status."""
    
    __tablename__ = "urls"
    
    id = Column(Integer, primary_key=True, index=True)
    url = Column(Text, unique=True, nullable=False, index=True)
    status = Column(String(20), default="pending", index=True)  # pending, processing, completed, failed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    meta = Column(JSON, default=dict)  # Renamed from metadata to avoid SQLAlchemy conflict
    
    # Relationships
    chunks = relationship("DocumentChunk", back_populates="url", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_urls_status_created', 'status', 'created_at'),
        Index('idx_urls_url_hash', 'url', postgresql_using='hash'),
    )


class DocumentChunk(Base):
    """Model for storing document chunks and their metadata."""
    
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    url_id = Column(Integer, ForeignKey("urls.id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding_id = Column(String(255), nullable=False, index=True)  # Reference to FAISS index
    meta = Column(JSON, default=dict)  # Renamed from metadata to avoid SQLAlchemy conflict
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    url = relationship("URL", back_populates="chunks")
    
    # Indexes
    __table_args__ = (
        Index('idx_chunks_url_chunk', 'url_id', 'chunk_index'),
        Index('idx_chunks_embedding_id', 'embedding_id'),
    )


class QueryLog(Base):
    """Model for logging queries and responses."""
    
    __tablename__ = "query_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    query_text = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    sources = Column(JSON, default=list)  # List of source documents used
    processing_time_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Indexes
    __table_args__ = (
        Index('idx_query_logs_created', 'created_at'),
        Index('idx_query_logs_processing_time', 'processing_time_ms'),
    )
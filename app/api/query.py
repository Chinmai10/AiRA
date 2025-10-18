"""Query API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import structlog
from typing import List

from app.database import get_db
from app.schemas import QueryRequest, QueryResponse, SourceInfo, VectorStoreStats
from app.services.rag_service import RAGService
from app.vector_store import vector_store

logger = structlog.get_logger()

router = APIRouter(prefix="/query", tags=["query"])

# Initialize RAG service
rag_service = RAGService()


@router.post("/", response_model=QueryResponse)
async def query_knowledge_base(
    request: QueryRequest,
    db: Session = Depends(get_db)
):
    """Query the knowledge base for information."""
    try:
        logger.info("Processing query", query=request.query[:100])
        
        # Process query using RAG service
        result = rag_service.process_query(
            query=request.query,
            max_results=request.max_results,
            similarity_threshold=request.similarity_threshold
        )
        
        # Check if there was an error
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        
        # Format sources
        sources = []
        for source in result.get("sources", []):
            source_info = SourceInfo(
                url=source.get("url", ""),
                title=source.get("title", ""),
                chunk_content=source.get("chunk_content", ""),
                similarity_score=source.get("similarity_score", 0.0),
                chunk_index=source.get("chunk_index", 0),
                scraped_at=source.get("scraped_at")
            )
            sources.append(source_info)
        
        response = QueryResponse(
            answer=result.get("answer", "No answer generated"),
            sources=sources,
            processing_time_ms=result.get("processing_time_ms", 0),
            total_chunks_searched=result.get("total_chunks_searched", 0),
            similar_chunks_found=result.get("similar_chunks_found"),
            relevant_chunks_used=result.get("relevant_chunks_used")
        )
        
        logger.info("Query processed successfully", 
                   processing_time=response.processing_time_ms,
                   sources_count=len(sources))
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Query processing failed", query=request.query, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/stats", response_model=VectorStoreStats)
async def get_vector_store_stats():
    """Get vector store statistics."""
    try:
        stats = vector_store.get_stats()
        
        return VectorStoreStats(
            total_vectors=stats["total_vectors"],
            dimension=stats["dimension"],
            index_type=stats["index_type"] or "Unknown",
            metadata_count=stats["metadata_count"],
            index_size_mb=stats["index_size_mb"]
        )
        
    except Exception as e:
        logger.error("Failed to get vector store stats", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/similarity-search")
async def similarity_search(
    query: str,
    k: int = 10,
    threshold: float = 0.0
):
    """Perform similarity search without generating an answer."""
    try:
        from app.services.embedding_service import EmbeddingService
        
        embedding_service = EmbeddingService()
        query_embedding = embedding_service.generate_single_embedding(query)
        
        if not query_embedding:
            raise HTTPException(status_code=500, detail="Failed to generate query embedding")
        
        similar_chunks = vector_store.search(
            query_embedding,
            k=k,
            score_threshold=threshold
        )
        
        return {
            "query": query,
            "results": similar_chunks,
            "total_found": len(similar_chunks)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Similarity search failed", query=query, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")

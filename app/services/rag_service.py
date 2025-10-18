"""RAG (Retrieval-Augmented Generation) service for query processing."""

import openai
import structlog
from typing import List, Dict, Any, Optional
import time

from app.config import settings
from app.services.embedding_service import EmbeddingService
from app.vector_store import vector_store
from app.database import get_db
from app.models import QueryLog, DocumentChunk, URL

logger = structlog.get_logger()

# Set OpenAI API key
openai.api_key = settings.openai_api_key


class RAGService:
    """Service for Retrieval-Augmented Generation."""
    
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.model = settings.openai_model
    
    def process_query(self, query: str, max_results: int = 5, 
                     similarity_threshold: float = 0.7) -> Dict[str, Any]:
        """Process a query and return an answer with sources."""
        start_time = time.time()
        
        try:
            logger.info("Processing query", query=query[:100], max_results=max_results)
            
            # Generate query embedding
            query_embedding = self.embedding_service.generate_single_embedding(query)
            if not query_embedding:
                return self._create_error_response("Failed to generate query embedding")
            
            # Search for similar chunks
            similar_chunks = vector_store.search(
                query_embedding, 
                k=max_results * 2,  # Get more results to filter
                score_threshold=similarity_threshold
            )
            
            if not similar_chunks:
                return self._create_no_results_response(query)
            
            # Filter and format results
            relevant_chunks = similar_chunks[:max_results]
            sources = self._format_sources(relevant_chunks)
            
            # Generate answer using RAG
            answer = self._generate_answer(query, relevant_chunks)
            
            processing_time = int((time.time() - start_time) * 1000)
            
            # Log the query
            self._log_query(query, answer, sources, processing_time)
            
            response = {
                "answer": answer,
                "sources": sources,
                "processing_time_ms": processing_time,
                "total_chunks_searched": vector_store.get_vector_count(),
                "similar_chunks_found": len(similar_chunks),
                "relevant_chunks_used": len(relevant_chunks)
            }
            
            logger.info("Query processed successfully", 
                       processing_time=processing_time,
                       sources_count=len(sources))
            
            return response
            
        except Exception as e:
            logger.error("Query processing failed", query=query, error=str(e))
            return self._create_error_response(str(e))
    
    def _generate_answer(self, query: str, chunks: List[Dict[str, Any]]) -> str:
        """Generate an answer using the retrieved chunks."""
        try:
            # Prepare context from chunks
            context_parts = []
            for i, chunk in enumerate(chunks, 1):
                content = chunk.get('metadata', {}).get('content', '')
                if content:
                    context_parts.append(f"Source {i}: {content[:500]}...")
            
            context = "\n\n".join(context_parts)
            
            # Create prompt for OpenAI
            prompt = f"""Based on the following context, please answer the question. 
            If the answer cannot be found in the context, please say so.

            Question: {query}

            Context:
            {context}

            Answer:"""
            
            # Generate answer using OpenAI
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that answers questions based on provided context. Be accurate and cite sources when possible."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.1
            )
            
            answer = response.choices[0].message.content.strip()
            return answer
            
        except Exception as e:
            logger.error("Answer generation failed", error=str(e))
            return "I apologize, but I encountered an error while generating an answer. Please try again."
    
    def _format_sources(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format source information from chunks."""
        sources = []
        
        try:
            db = next(get_db())
            
            for chunk in chunks:
                chunk_id = chunk.get('chunk_id', '')
                similarity_score = chunk.get('similarity_score', 0.0)
                
                # Get additional metadata from database
                chunk_record = db.query(DocumentChunk).filter(
                    DocumentChunk.embedding_id == chunk_id
                ).first()
                
                if chunk_record:
                    url_record = chunk_record.url
                    source = {
                        "url": url_record.url,
                        "title": chunk_record.metadata.get('title', ''),
                        "chunk_content": chunk_record.content[:300] + "..." if len(chunk_record.content) > 300 else chunk_record.content,
                        "similarity_score": round(similarity_score, 3),
                        "chunk_index": chunk_record.chunk_index,
                        "scraped_at": url_record.created_at.isoformat() if url_record.created_at else None
                    }
                    sources.append(source)
            
            db.close()
            
        except Exception as e:
            logger.error("Failed to format sources", error=str(e))
        
        return sources
    
    def _log_query(self, query: str, answer: str, sources: List[Dict[str, Any]], 
                   processing_time: int):
        """Log query to database."""
        try:
            db = next(get_db())
            
            query_log = QueryLog(
                query_text=query,
                response=answer,
                sources=sources,
                processing_time_ms=processing_time
            )
            
            db.add(query_log)
            db.commit()
            db.close()
            
        except Exception as e:
            logger.error("Failed to log query", error=str(e))
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create an error response."""
        return {
            "answer": f"I encountered an error while processing your query: {error_message}",
            "sources": [],
            "processing_time_ms": 0,
            "error": error_message
        }
    
    def _create_no_results_response(self, query: str) -> Dict[str, Any]:
        """Create a response when no relevant results are found."""
        return {
            "answer": "I couldn't find relevant information to answer your question. Please try rephrasing your query or adding more content to the knowledge base.",
            "sources": [],
            "processing_time_ms": 0,
            "total_chunks_searched": vector_store.get_vector_count()
        }

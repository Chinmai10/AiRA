"""Embedding service for generating text embeddings using OpenAI."""

import openai
import structlog
from typing import List, Dict, Any, Optional
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = structlog.get_logger()

# Set OpenAI API key
openai.api_key = settings.openai_api_key


class EmbeddingService:
    """Service for generating text embeddings using OpenAI."""
    
    def __init__(self):
        self.model = settings.embedding_model
        self.dimension = settings.embedding_dimension
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts."""
        try:
            if not texts:
                return []
            
            logger.info("Generating embeddings", texts_count=len(texts))
            
            # Prepare texts for API call
            processed_texts = [self._prepare_text(text) for text in texts]
            
            # Generate embeddings in batches to avoid rate limits
            embeddings = []
            batch_size = 100  # OpenAI allows up to 2048 inputs per request
            
            for i in range(0, len(processed_texts), batch_size):
                batch = processed_texts[i:i + batch_size]
                batch_embeddings = self._generate_batch_embeddings(batch)
                embeddings.extend(batch_embeddings)
            
            logger.info("Embeddings generated successfully", 
                       total_embeddings=len(embeddings),
                       dimension=len(embeddings[0]) if embeddings else 0)
            
            return embeddings
            
        except Exception as e:
            logger.error("Embedding generation failed", error=str(e))
            raise
    
    def _generate_batch_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a batch of texts."""
        try:
            response = openai.Embedding.create(
                input=texts,
                model=self.model
            )
            
            embeddings = [item['embedding'] for item in response['data']]
            return embeddings
            
        except Exception as e:
            logger.error("Batch embedding generation failed", 
                        batch_size=len(texts),
                        error=str(e))
            raise
    
    def _prepare_text(self, text: str) -> str:
        """Prepare text for embedding generation."""
        if not text:
            return ""
        
        # Truncate if too long (OpenAI has a limit)
        max_length = 8192  # Conservative limit for text-embedding-ada-002
        if len(text) > max_length:
            text = text[:max_length]
            logger.warning("Text truncated for embedding", 
                         original_length=len(text),
                         truncated_length=max_length)
        
        return text.strip()
    
    def generate_single_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding for a single text."""
        try:
            embeddings = self.generate_embeddings([text])
            return embeddings[0] if embeddings else None
        except Exception as e:
            logger.error("Single embedding generation failed", error=str(e))
            return None
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings."""
        return self.dimension
    
    def validate_embedding(self, embedding: List[float]) -> bool:
        """Validate if an embedding is properly formatted."""
        if not embedding or not isinstance(embedding, list):
            return False
        
        if len(embedding) != self.dimension:
            return False
        
        # Check if all values are numeric
        try:
            [float(x) for x in embedding]
            return True
        except (ValueError, TypeError):
            return False

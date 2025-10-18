"""FAISS vector database implementation."""

import os
import pickle
import numpy as np
import faiss
from typing import List, Tuple, Optional, Dict, Any
import structlog
from pathlib import Path

from app.config import settings

logger = structlog.get_logger()


class FAISSVectorStore:
    """FAISS-based vector store for embeddings."""
    
    def __init__(self):
        self.index_path = Path(settings.faiss_index_path)
        self.index_path.mkdir(parents=True, exist_ok=True)
        
        self.index_file = self.index_path / "faiss_index.bin"
        self.metadata_file = self.index_path / "metadata.pkl"
        
        self.index: Optional[faiss.Index] = None
        self.metadata: Dict[str, Any] = {}
        self.dimension = settings.embedding_dimension
        
        self._load_or_create_index()
    
    def _load_or_create_index(self):
        """Load existing index or create new one."""
        try:
            if self.index_file.exists() and self.metadata_file.exists():
                self._load_index()
                logger.info("Loaded existing FAISS index", 
                          vectors_count=len(self.metadata),
                          dimension=self.dimension)
            else:
                self._create_new_index()
                logger.info("Created new FAISS index", dimension=self.dimension)
        except Exception as e:
            logger.error("Failed to load/create index", error=str(e))
            self._create_new_index()
    
    def _create_new_index(self):
        """Create a new FAISS index."""
        # Using IndexFlatIP for inner product (cosine similarity)
        self.index = faiss.IndexFlatIP(self.dimension)
        self.metadata = {}
        self._save_index()
    
    def _load_index(self):
        """Load existing FAISS index and metadata."""
        try:
            # Load FAISS index
            self.index = faiss.read_index(str(self.index_file))
            
            # Load metadata
            with open(self.metadata_file, 'rb') as f:
                self.metadata = pickle.load(f)
                
        except Exception as e:
            logger.error("Failed to load index", error=str(e))
            raise
    
    def _save_index(self):
        """Save FAISS index and metadata."""
        try:
            # Save FAISS index
            if self.index:
                faiss.write_index(self.index, str(self.index_file))
            
            # Save metadata
            with open(self.metadata_file, 'wb') as f:
                pickle.dump(self.metadata, f)
                
            logger.debug("Saved FAISS index and metadata")
        except Exception as e:
            logger.error("Failed to save index", error=str(e))
            raise
    
    def add_vectors(self, embeddings: List[List[float]], chunk_ids: List[str], 
                   chunk_metadata: List[Dict[str, Any]]) -> bool:
        """Add vectors to the index."""
        try:
            if not embeddings or not chunk_ids:
                return False
            
            # Convert to numpy array
            embeddings_array = np.array(embeddings, dtype=np.float32)
            
            # Normalize vectors for cosine similarity
            faiss.normalize_L2(embeddings_array)
            
            # Add to index
            start_id = self.index.ntotal
            self.index.add(embeddings_array)
            
            # Store metadata
            for i, (chunk_id, metadata) in enumerate(zip(chunk_ids, chunk_metadata)):
                vector_id = start_id + i
                self.metadata[str(vector_id)] = {
                    'chunk_id': chunk_id,
                    'metadata': metadata,
                    'embedding': embeddings[i]  # Store original embedding
                }
            
            # Save index
            self._save_index()
            
            logger.info("Added vectors to index", 
                       count=len(embeddings),
                       total_vectors=self.index.ntotal)
            return True
            
        except Exception as e:
            logger.error("Failed to add vectors", error=str(e))
            return False
    
    def search(self, query_embedding: List[float], k: int = 10, 
              score_threshold: float = 0.0) -> List[Dict[str, Any]]:
        """Search for similar vectors."""
        try:
            if not query_embedding or self.index.ntotal == 0:
                return []
            
            # Convert to numpy array and normalize
            query_array = np.array([query_embedding], dtype=np.float32)
            faiss.normalize_L2(query_array)
            
            # Search
            scores, indices = self.index.search(query_array, min(k, self.index.ntotal))
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1 or score < score_threshold:
                    continue
                
                if str(idx) in self.metadata:
                    result = self.metadata[str(idx)].copy()
                    result['similarity_score'] = float(score)
                    result['vector_id'] = int(idx)
                    results.append(result)
            
            logger.debug("Vector search completed", 
                        query_results=len(results),
                        max_score=float(scores[0][0]) if len(scores[0]) > 0 else 0.0)
            
            return results
            
        except Exception as e:
            logger.error("Failed to search vectors", error=str(e))
            return []
    
    def get_vector_count(self) -> int:
        """Get total number of vectors in the index."""
        return self.index.ntotal if self.index else 0
    
    def delete_vectors(self, vector_ids: List[int]) -> bool:
        """Delete vectors by their IDs."""
        try:
            if not vector_ids:
                return True
            
            # Remove from metadata
            for vector_id in vector_ids:
                if str(vector_id) in self.metadata:
                    del self.metadata[str(vector_id)]
            
            # FAISS doesn't support direct deletion, so we need to rebuild
            # For production, consider using IndexIVFFlat or similar
            logger.warning("Vector deletion requires index rebuild - not implemented")
            
            return True
            
        except Exception as e:
            logger.error("Failed to delete vectors", error=str(e))
            return False
    
    def optimize_index(self):
        """Optimize the index for better performance."""
        try:
            if self.index and hasattr(self.index, 'make_direct_map'):
                self.index.make_direct_map()
                logger.info("Optimized FAISS index")
        except Exception as e:
            logger.error("Failed to optimize index", error=str(e))
    
    def get_stats(self) -> Dict[str, Any]:
        """Get index statistics."""
        return {
            'total_vectors': self.get_vector_count(),
            'dimension': self.dimension,
            'index_type': type(self.index).__name__ if self.index else None,
            'metadata_count': len(self.metadata),
            'index_size_mb': self.index_file.stat().st_size / (1024 * 1024) if self.index_file.exists() else 0
        }


# Global vector store instance
vector_store = FAISSVectorStore()

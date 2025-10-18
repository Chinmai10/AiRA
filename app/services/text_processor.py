"""Text processing service for chunking and cleaning text."""

import re
import structlog
from typing import List, Dict, Any
from app.config import settings

logger = structlog.get_logger()


class TextProcessor:
    """Text processor for chunking and cleaning text content."""
    
    def __init__(self):
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
    
    def chunk_text(self, text: str, chunk_size: int = None, 
                   chunk_overlap: int = None) -> List[str]:
        """Split text into overlapping chunks."""
        try:
            chunk_size = chunk_size or self.chunk_size
            chunk_overlap = chunk_overlap or self.chunk_overlap
            
            if not text or len(text.strip()) < chunk_size // 2:
                return [text.strip()] if text.strip() else []
            
            # Clean text first
            cleaned_text = self._clean_text(text)
            
            # Split into sentences for better chunk boundaries
            sentences = self._split_into_sentences(cleaned_text)
            
            chunks = []
            current_chunk = ""
            current_length = 0
            
            for sentence in sentences:
                sentence_length = len(sentence)
                
                # If adding this sentence would exceed chunk size
                if current_length + sentence_length > chunk_size and current_chunk:
                    chunks.append(current_chunk.strip())
                    
                    # Start new chunk with overlap
                    overlap_text = self._get_overlap_text(current_chunk, chunk_overlap)
                    current_chunk = overlap_text + " " + sentence
                    current_length = len(current_chunk)
                else:
                    current_chunk += " " + sentence if current_chunk else sentence
                    current_length = len(current_chunk)
            
            # Add the last chunk
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            
            # Filter out chunks that are too short
            chunks = [chunk for chunk in chunks if len(chunk) > 50]
            
            logger.info("Text chunking completed", 
                       original_length=len(text),
                       chunks_created=len(chunks),
                       avg_chunk_size=sum(len(chunk) for chunk in chunks) // len(chunks) if chunks else 0)
            
            return chunks
            
        except Exception as e:
            logger.error("Text chunking failed", error=str(e))
            return []
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s.,!?;:\-()"\']+', '', text)
        
        # Remove multiple consecutive punctuation
        text = re.sub(r'([.,!?;:])\1+', r'\1', text)
        
        return text.strip()
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        # Simple sentence splitting regex
        sentence_endings = r'[.!?]+'
        sentences = re.split(sentence_endings, text)
        
        # Clean and filter sentences
        cleaned_sentences = []
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and len(sentence) > 10:  # Filter out very short sentences
                cleaned_sentences.append(sentence)
        
        return cleaned_sentences
    
    def _get_overlap_text(self, chunk: str, overlap_size: int) -> str:
        """Get overlap text from the end of a chunk."""
        if len(chunk) <= overlap_size:
            return chunk
        
        # Find a good break point (end of sentence or word)
        overlap_text = chunk[-overlap_size:]
        
        # Try to break at sentence boundary
        sentence_break = overlap_text.find('. ')
        if sentence_break > overlap_size // 2:
            return overlap_text[sentence_break + 2:]
        
        # Try to break at word boundary
        word_break = overlap_text.find(' ')
        if word_break > 0:
            return overlap_text[word_break + 1:]
        
        return overlap_text
    
    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extract keywords from text."""
        try:
            # Simple keyword extraction (in production, use more sophisticated methods)
            words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
            
            # Filter out common stop words
            stop_words = {
                'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with',
                'by', 'from', 'up', 'about', 'into', 'through', 'during', 'before',
                'after', 'above', 'below', 'between', 'among', 'this', 'that', 'these',
                'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'is', 'are',
                'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did',
                'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can',
                'a', 'an', 'some', 'any', 'all', 'every', 'each', 'much', 'many',
                'more', 'most', 'few', 'little', 'less', 'least', 'own', 'other'
            }
            
            filtered_words = [word for word in words if word not in stop_words]
            
            # Count word frequency
            word_freq = {}
            for word in filtered_words:
                word_freq[word] = word_freq.get(word, 0) + 1
            
            # Sort by frequency and return top keywords
            sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
            keywords = [word for word, freq in sorted_words[:max_keywords]]
            
            return keywords
            
        except Exception as e:
            logger.error("Keyword extraction failed", error=str(e))
            return []

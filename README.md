# Scalable Web-Aware RAG Engine

A high-performance, asynchronous web content ingestion and retrieval system built with FastAPI, PostgreSQL, FAISS, and Redis.

## System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Client App    │    │   Web Browser   │    │   API Client    │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          └──────────────────────┼──────────────────────┘
                                 │ HTTP/HTTPS
                    ┌─────────────▼─────────────┐
                    │      FastAPI Server       │
                    │   (Ingestion & Query APIs) │
                    └─────────────┬─────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │       Redis Queue         │
                    │   (Job Queue Management)  │
                    └─────────────┬─────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │    Background Workers     │
                    │ (URL Processing & Embedding) │
                    └─────────────┬─────────────┘
                                  │
              ┌───────────────────┼───────────────────┐
              │                   │                   │
    ┌─────────▼─────────┐ ┌───────▼───────┐ ┌────────▼────────┐
    │   PostgreSQL      │ │    FAISS      │ │   Web Scraper   │
    │ (Metadata Store)  │ │ (Vector DB)   │ │   (Content      │
    │                   │ │               │ │   Extraction)   │
    └───────────────────┘ └───────────────┘ └─────────────────┘
```

## Architecture Decisions & Technology Choices

### Core Technologies

1. **FastAPI**: 
   - High-performance async framework
   - Automatic API documentation
   - Built-in validation and serialization
   - Excellent for real-time applications

2. **PostgreSQL**:
   - ACID compliance for data integrity
   - Excellent JSON support for flexible metadata
   - Strong consistency for job tracking
   - Mature ecosystem and tooling

3. **FAISS (Facebook AI Similarity Search)**:
   - Highly optimized vector similarity search
   - GPU acceleration support
   - Memory-efficient indexing
   - Excellent performance for large-scale vector operations

4. **Redis**:
   - High-performance in-memory data store
   - Built-in pub/sub for real-time updates
   - Reliable job queue implementation
   - Excellent for caching and session management

5. **Celery**:
   - Distributed task queue system
   - Reliable task execution with retries
   - Monitoring and management tools
   - Scalable worker deployment

### Design Principles

1. **Asynchronous Processing**: All heavy operations (web scraping, embedding generation) run in background
2. **Scalability**: Horizontal scaling through worker processes and database sharding
3. **Reliability**: Job retry mechanisms and error handling
4. **Performance**: Caching, connection pooling, and optimized queries
5. **Monitoring**: Comprehensive logging and metrics collection

## Database Schema

### PostgreSQL Metadata Store

```sql
-- URLs and ingestion tracking
CREATE TABLE urls (
    id SERIAL PRIMARY KEY,
    url TEXT UNIQUE NOT NULL,
    status VARCHAR(20) DEFAULT 'pending', -- pending, processing, completed, failed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP NULL,
    error_message TEXT NULL,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Document chunks for reference
CREATE TABLE document_chunks (
    id SERIAL PRIMARY KEY,
    url_id INTEGER REFERENCES urls(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding_id VARCHAR(255) NOT NULL, -- Reference to FAISS index
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Query history for analytics
CREATE TABLE query_logs (
    id SERIAL PRIMARY KEY,
    query_text TEXT NOT NULL,
    response TEXT NOT NULL,
    sources JSONB DEFAULT '[]'::jsonb,
    processing_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_urls_status ON urls(status);
CREATE INDEX idx_urls_created_at ON urls(created_at);
CREATE INDEX idx_chunks_url_id ON document_chunks(url_id);
CREATE INDEX idx_chunks_embedding_id ON document_chunks(embedding_id);
```

### FAISS Vector Store

- **Index Type**: IndexFlatIP (Inner Product) for cosine similarity
- **Dimension**: 1536 (OpenAI text-embedding-ada-002)
- **Storage**: Persistent index with metadata mapping

## API Documentation

### Ingestion API

#### POST /ingest-url
Submit a URL for asynchronous processing.

**Request Body:**
```json
{
  "url": "https://example.com/article",
  "metadata": {
    "title": "Optional title",
    "description": "Optional description"
  }
}
```

**Response (202 Accepted):**
```json
{
  "job_id": "uuid-string",
  "status": "accepted",
  "message": "URL queued for processing",
  "estimated_completion": "2024-01-15T10:30:00Z"
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/ingest-url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/article"}'
```

#### GET /ingest-status/{job_id}
Check the status of an ingestion job.

**Response:**
```json
{
  "job_id": "uuid-string",
  "status": "completed",
  "progress": 100,
  "chunks_created": 15,
  "processing_time": 45.2
}
```

### Query API

#### POST /query
Query the knowledge base for information.

**Request Body:**
```json
{
  "query": "What is machine learning?",
  "max_results": 5,
  "similarity_threshold": 0.7
}
```

**Response:**
```json
{
  "answer": "Machine learning is a subset of artificial intelligence...",
  "sources": [
    {
      "url": "https://example.com/ml-guide",
      "title": "Machine Learning Guide",
      "chunk_content": "Machine learning is...",
      "similarity_score": 0.95
    }
  ],
  "processing_time_ms": 234,
  "total_chunks_searched": 1250
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is machine learning?"}'
```

#### GET /health
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "services": {
    "database": "connected",
    "redis": "connected",
    "vector_db": "connected"
  }
}
```

## Setup Instructions

### Prerequisites
- Python 3.9+
- PostgreSQL 12+
- Redis 6+
- Docker (optional)

### Environment Variables
Create a `.env` file with the following variables:

```bash
# Database
DATABASE_URL=postgresql://username:password@localhost:5432/rag_engine

# Redis
REDIS_URL=redis://localhost:6379/0

# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here

# Application
APP_NAME=RAG Engine
DEBUG=False
LOG_LEVEL=INFO

# FAISS
FAISS_INDEX_PATH=./data/faiss_index
EMBEDDING_DIMENSION=1536
```

### Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd rag-engine
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up PostgreSQL:**
```bash
# Create database
createdb rag_engine

# Run migrations
python scripts/migrate.py
```

4. **Start Redis:**
```bash
redis-server
```

5. **Initialize FAISS index:**
```bash
python scripts/init_faiss.py
```

6. **Run the application:**
```bash
# Start API server
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Start background workers (in separate terminal)
celery -A app.worker worker --loglevel=info
```

### Docker Setup

```bash
# Build and run with docker-compose
docker-compose up --build

# Or run individual services
docker-compose up postgres redis
docker-compose up api
docker-compose up worker
```

## Demo Video

[Demo Video Link - 8 minutes]
- URL ingestion workflow
- Background processing demonstration
- Query API usage
- System monitoring and health checks

## Performance Considerations

### Scalability
- **Horizontal Scaling**: Multiple worker processes can be deployed
- **Database Sharding**: Partition URLs table by hash for large datasets
- **Caching**: Redis caching for frequent queries
- **Load Balancing**: Multiple API instances behind a load balancer

### Optimization
- **Connection Pooling**: Database and Redis connection pools
- **Batch Processing**: Batch embedding generation for efficiency
- **Index Optimization**: Regular FAISS index optimization
- **Query Optimization**: Database query optimization and indexing

## Monitoring & Observability

- **Health Checks**: Comprehensive service health monitoring
- **Metrics**: Processing time, queue depth, error rates
- **Logging**: Structured logging with correlation IDs
- **Alerts**: Automated alerts for system failures

## Security Considerations

- **Input Validation**: Comprehensive URL and query validation
- **Rate Limiting**: API rate limiting to prevent abuse
- **Authentication**: Optional JWT-based authentication
- **Data Privacy**: Secure handling of user queries and content

## Future Enhancements

1. **Multi-language Support**: Support for multiple languages
2. **Real-time Updates**: WebSocket support for real-time updates
3. **Advanced RAG**: Hybrid search with keyword and semantic search
4. **User Management**: User authentication and personal knowledge bases
5. **Analytics Dashboard**: Web-based monitoring and analytics interface

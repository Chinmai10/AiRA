# API Reference

## Base URL
```
http://localhost:8000
```

## Authentication
Currently, the API does not require authentication. In production, implement JWT-based authentication.

## Response Format
All API responses follow a consistent format:

### Success Response
```json
{
  "data": {...},
  "message": "Success message",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Error Response
```json
{
  "error": "Error message",
  "detail": "Detailed error information",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## Endpoints

### Health Check

#### GET /health
Check the overall health of the system.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "services": {
    "database": "connected",
    "redis": "connected",
    "vector_db": "connected"
  },
  "version": "1.0.0",
  "vector_count": 1250
}
```

#### GET /health/ready
Kubernetes readiness probe.

#### GET /health/live
Kubernetes liveness probe.

### URL Ingestion

#### POST /ingest/url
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
  "estimated_completion": "2024-01-15T10:35:00Z"
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/article"}'
```

#### GET /ingest/status/{job_id}
Check the status of an ingestion job.

**Response:**
```json
{
  "job_id": "uuid-string",
  "status": "completed",
  "progress": 100,
  "chunks_created": 15,
  "processing_time": 45.2,
  "error_message": null
}
```

**Status Values:**
- `pending`: Job is queued
- `processing`: Job is being processed
- `completed`: Job completed successfully
- `failed`: Job failed with error

#### GET /ingest/urls
List URLs with optional filtering.

**Query Parameters:**
- `status` (optional): Filter by status (pending, processing, completed, failed)
- `limit` (optional): Maximum number of results (default: 100)
- `offset` (optional): Number of results to skip (default: 0)

**Response:**
```json
[
  {
    "id": 1,
    "url": "https://example.com/article",
    "status": "completed",
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-15T10:35:00Z",
    "processed_at": "2024-01-15T10:35:00Z",
    "error_message": null,
    "metadata": {}
  }
]
```

#### DELETE /ingest/url/{url_id}
Delete a URL and its associated data.

**Response:**
```json
{
  "message": "URL deleted successfully"
}
```

### Query

#### POST /query/
Query the knowledge base for information.

**Request Body:**
```json
{
  "query": "What is machine learning?",
  "max_results": 5,
  "similarity_threshold": 0.7
}
```

**Parameters:**
- `query` (required): Query text (1-1000 characters)
- `max_results` (optional): Maximum number of results (1-20, default: 5)
- `similarity_threshold` (optional): Similarity threshold (0.0-1.0, default: 0.7)

**Response:**
```json
{
  "answer": "Machine learning is a subset of artificial intelligence...",
  "sources": [
    {
      "url": "https://example.com/ml-guide",
      "title": "Machine Learning Guide",
      "chunk_content": "Machine learning is...",
      "similarity_score": 0.95,
      "chunk_index": 2,
      "scraped_at": "2024-01-15T10:30:00Z"
    }
  ],
  "processing_time_ms": 234,
  "total_chunks_searched": 1250,
  "similar_chunks_found": 8,
  "relevant_chunks_used": 5
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/query/" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is machine learning?"}'
```

#### GET /query/stats
Get vector store statistics.

**Response:**
```json
{
  "total_vectors": 1250,
  "dimension": 1536,
  "index_type": "IndexFlatIP",
  "metadata_count": 1250,
  "index_size_mb": 15.2
}
```

#### POST /query/similarity-search
Perform similarity search without generating an answer.

**Request Body:**
```json
{
  "query": "machine learning algorithms",
  "k": 10,
  "threshold": 0.0
}
```

**Response:**
```json
{
  "query": "machine learning algorithms",
  "results": [
    {
      "chunk_id": "job_123_0",
      "metadata": {
        "url_id": 1,
        "chunk_index": 0,
        "content": "Machine learning algorithms..."
      },
      "similarity_score": 0.95,
      "vector_id": 123
    }
  ],
  "total_found": 8
}
```

### Application Info

#### GET /
Root endpoint with basic information.

**Response:**
```json
{
  "message": "RAG Engine API",
  "version": "1.0.0",
  "docs": "/docs"
}
```

#### GET /info
Detailed application information.

**Response:**
```json
{
  "name": "RAG Engine",
  "version": "1.0.0",
  "description": "A scalable, web-aware RAG engine",
  "features": [
    "Asynchronous URL processing",
    "Vector similarity search",
    "RAG-based query answering",
    "Scalable architecture",
    "Real-time status tracking"
  ],
  "endpoints": {
    "ingestion": "/ingest",
    "query": "/query",
    "health": "/health",
    "docs": "/docs"
  }
}
```

## Error Codes

### HTTP Status Codes
- `200 OK`: Successful request
- `202 Accepted`: Request accepted for processing
- `400 Bad Request`: Invalid request parameters
- `404 Not Found`: Resource not found
- `409 Conflict`: Resource already exists or conflict
- `422 Unprocessable Entity`: Validation error
- `500 Internal Server Error`: Server error
- `503 Service Unavailable`: Service not ready

### Common Error Responses

#### Validation Error (422)
```json
{
  "detail": [
    {
      "loc": ["body", "url"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

#### Not Found (404)
```json
{
  "detail": "Job not found"
}
```

#### Conflict (409)
```json
{
  "detail": "URL has already been processed successfully"
}
```

## Rate Limiting
- Default: 100 requests per minute
- Burst limit: 200 requests
- Headers included in responses:
  - `X-RateLimit-Limit`
  - `X-RateLimit-Remaining`
  - `X-RateLimit-Reset`

## WebSocket Support
Currently not implemented. Future enhancement for real-time updates.

## Pagination
List endpoints support pagination:
- `limit`: Number of items per page
- `offset`: Number of items to skip
- Response includes total count when available

## Filtering and Sorting
- Filter by status in `/ingest/urls`
- Sort by creation date (descending by default)
- More filtering options planned for future releases

# Demo Guide

This guide walks you through demonstrating the RAG Engine system.

## Quick Start Demo

### 1. Start the System

```bash
# Using Docker Compose (Recommended)
docker-compose up --build

# Or manually
make quick-start
```

### 2. Verify System Health

```bash
# Check health endpoint
curl http://localhost:8000/health

# Expected response:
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

### 3. Ingest Content

Submit URLs for processing:

```bash
# Ingest a Wikipedia article
curl -X POST "http://localhost:8000/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://en.wikipedia.org/wiki/Machine_learning"}'

# Expected response:
{
  "job_id": "uuid-string",
  "status": "accepted",
  "message": "URL queued for processing"
}
```

### 4. Check Processing Status

```bash
# Check job status (replace with actual job_id)
curl "http://localhost:8000/ingest/status/{job_id}"

# Wait for status to become "completed"
```

### 5. Query the Knowledge Base

```bash
# Ask questions about the ingested content
curl -X POST "http://localhost:8000/query/" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is machine learning?"}'

# Expected response:
{
  "answer": "Machine learning is a subset of artificial intelligence...",
  "sources": [
    {
      "url": "https://en.wikipedia.org/wiki/Machine_learning",
      "title": "Machine learning - Wikipedia",
      "chunk_content": "Machine learning (ML) is...",
      "similarity_score": 0.95
    }
  ],
  "processing_time_ms": 234
}
```

## Demo Scenarios

### Scenario 1: Technical Documentation

1. **Ingest technical articles:**
```bash
curl -X POST "http://localhost:8000/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://docs.python.org/3/tutorial/"}'
```

2. **Query for specific information:**
```bash
curl -X POST "http://localhost:8000/query/" \
  -H "Content-Type: application/json" \
  -d '{"query": "How do I create a Python function?"}'
```

### Scenario 2: News and Current Events

1. **Ingest news articles:**
```bash
curl -X POST "http://localhost:8000/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example-news.com/tech-article"}'
```

2. **Query for updates:**
```bash
curl -X POST "http://localhost:8000/query/" \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the latest developments in AI?"}'
```

### Scenario 3: Academic Papers

1. **Ingest research papers:**
```bash
curl -X POST "http://localhost:8000/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://arxiv.org/abs/example-paper"}'
```

2. **Query for research insights:**
```bash
curl -X POST "http://localhost:8000/query/" \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the key findings in this research?"}'
```

## Monitoring and Observability

### View System Statistics

```bash
# Get vector store stats
curl "http://localhost:8000/query/stats"

# List processed URLs
curl "http://localhost:8000/ingest/urls"
```

### Monitor Background Processing

1. **Access Celery Flower (if running):**
   - URL: http://localhost:5555
   - Monitor task queues and worker status

2. **Check Docker logs:**
```bash
# View all logs
docker-compose logs

# View specific service logs
docker-compose logs worker
docker-compose logs api
```

### Performance Testing

```bash
# Run the test suite
python scripts/test_system.py

# Test with multiple URLs
for url in "https://example1.com" "https://example2.com" "https://example3.com"; do
  curl -X POST "http://localhost:8000/ingest/url" \
    -H "Content-Type: application/json" \
    -d "{\"url\": \"$url\"}"
done
```

## Demo Script (5-10 minutes)

### Introduction (1 minute)
- Explain the RAG Engine concept
- Show system architecture diagram
- Highlight key features: async processing, vector search, RAG

### Live Demo (6-8 minutes)

1. **Show system status** (30 seconds)
   - Health check endpoint
   - Vector store statistics

2. **Ingest content** (2 minutes)
   - Submit a URL for processing
   - Show job status tracking
   - Demonstrate async processing

3. **Query the knowledge base** (2 minutes)
   - Ask questions about ingested content
   - Show source attribution
   - Demonstrate different query types

4. **Show monitoring** (1-2 minutes)
   - Vector store stats
   - Processing logs
   - Celery Flower dashboard

5. **Performance demo** (1 minute)
   - Multiple concurrent requests
   - Response times
   - System scalability

### Conclusion (1 minute)
- Summarize key benefits
- Discuss scalability features
- Highlight production readiness

## Troubleshooting Demo Issues

### Common Issues

1. **Services not starting:**
```bash
# Check Docker status
docker-compose ps

# Restart services
docker-compose restart
```

2. **Database connection errors:**
```bash
# Check PostgreSQL logs
docker-compose logs postgres

# Verify database is ready
docker-compose exec postgres pg_isready
```

3. **Worker not processing jobs:**
```bash
# Check worker logs
docker-compose logs worker

# Restart worker
docker-compose restart worker
```

4. **OpenAI API errors:**
   - Verify API key is set
   - Check API rate limits
   - Ensure sufficient credits

### Reset for Clean Demo

```bash
# Stop all services
docker-compose down

# Remove data volumes
docker-compose down -v

# Restart with clean state
docker-compose up --build
```

## Demo Best Practices

1. **Prepare URLs in advance** - Have 3-5 URLs ready for ingestion
2. **Test queries beforehand** - Ensure your test questions return good results
3. **Have backup content** - Prepare alternative URLs if some fail to load
4. **Monitor system resources** - Ensure sufficient memory and CPU
5. **Practice the flow** - Rehearse the demo sequence multiple times
6. **Prepare for questions** - Be ready to explain technical details
7. **Show real-time updates** - Use multiple terminal windows to show live processing

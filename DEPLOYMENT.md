# Deployment Guide

## Production Deployment

### Prerequisites
- Docker and Docker Compose
- OpenAI API key
- PostgreSQL database (or use included container)
- Redis instance (or use included container)

### Environment Variables

Create a `.env` file with the following variables:

```bash
# Database
DATABASE_URL=postgresql://username:password@host:5432/rag_engine
POSTGRES_DB=rag_engine
POSTGRES_USER=rag_user
POSTGRES_PASSWORD=your_secure_password

# Redis
REDIS_URL=redis://host:6379/0

# OpenAI
OPENAI_API_KEY=your_openai_api_key_here

# Security
SECRET_KEY=your_very_secure_secret_key_here

# Application
DEBUG=False
LOG_LEVEL=INFO
```

### Docker Deployment

1. **Clone the repository:**
```bash
git clone <repository-url>
cd rag-engine
```

2. **Set up environment:**
```bash
cp env.example .env
# Edit .env with your configuration
```

3. **Deploy with Docker Compose:**
```bash
# Development
docker-compose up --build

# Production
docker-compose -f docker-compose.prod.yml up -d --build
```

### Manual Deployment

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Set up database:**
```bash
python scripts/migrate.py
```

3. **Initialize vector store:**
```bash
python scripts/init_faiss.py
```

4. **Start services:**
```bash
# Start API server
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Start worker (in separate terminal)
celery -A app.worker worker --loglevel=info

# Start monitoring (optional)
celery -A app.worker flower
```

### Scaling

#### Horizontal Scaling
- Deploy multiple API instances behind a load balancer
- Scale worker processes: `docker-compose up --scale worker=3`
- Use Redis Cluster for high availability

#### Database Scaling
- Use read replicas for query operations
- Implement connection pooling
- Consider database sharding for very large datasets

#### Vector Store Scaling
- Use FAISS with GPU acceleration
- Implement index sharding
- Consider distributed vector databases (Pinecone, Weaviate)

### Monitoring

#### Health Checks
- API: `GET /health`
- Readiness: `GET /health/ready`
- Liveness: `GET /health/live`

#### Metrics
- Vector store statistics: `GET /query/stats`
- Celery monitoring: Flower UI at port 5555
- Application logs: Structured JSON logging

#### Alerts
- Database connection failures
- Redis connectivity issues
- Worker process failures
- High error rates

### Security

#### Production Security Checklist
- [ ] Use HTTPS in production
- [ ] Set strong SECRET_KEY
- [ ] Configure CORS appropriately
- [ ] Use environment variables for secrets
- [ ] Enable rate limiting
- [ ] Implement authentication (if needed)
- [ ] Regular security updates
- [ ] Database access controls

#### Network Security
- Use private networks for database/Redis
- Implement firewall rules
- Use SSL/TLS for all connections
- Regular security audits

### Backup and Recovery

#### Database Backup
```bash
# Create backup
pg_dump rag_engine > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore backup
psql rag_engine < backup_file.sql
```

#### Vector Store Backup
```bash
# Backup FAISS index
cp -r ./data/faiss_index ./backups/faiss_index_$(date +%Y%m%d_%H%M%S)
```

### Performance Tuning

#### Database Optimization
- Create appropriate indexes
- Optimize query patterns
- Use connection pooling
- Regular VACUUM and ANALYZE

#### Vector Store Optimization
- Use appropriate FAISS index type
- Regular index optimization
- Batch operations when possible
- Monitor memory usage

#### Application Optimization
- Use async operations
- Implement caching strategies
- Optimize embedding generation
- Monitor resource usage

### Troubleshooting

#### Common Issues

1. **Database Connection Errors**
   - Check DATABASE_URL format
   - Verify database is running
   - Check network connectivity

2. **Redis Connection Errors**
   - Verify REDIS_URL
   - Check Redis server status
   - Verify authentication

3. **OpenAI API Errors**
   - Check API key validity
   - Monitor rate limits
   - Verify model availability

4. **Worker Process Issues**
   - Check Celery configuration
   - Monitor task queue
   - Review worker logs

#### Log Analysis
```bash
# View application logs
docker-compose logs api

# View worker logs
docker-compose logs worker

# Follow logs in real-time
docker-compose logs -f api worker
```

### Maintenance

#### Regular Tasks
- Monitor disk usage
- Update dependencies
- Review and rotate logs
- Database maintenance
- Security updates

#### Performance Monitoring
- Response times
- Throughput metrics
- Error rates
- Resource utilization

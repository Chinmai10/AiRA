import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    # Database
    database_url: str = Field(default="postgresql://localhost/rag_engine", alias="DATABASE_URL")
    db_pool_size: int = Field(default=20, alias="DB_POOL_SIZE")
    db_max_overflow: int = Field(default=10, alias="DB_MAX_OVERFLOW")
    db_pool_timeout: int = Field(default=30, alias="DB_POOL_TIMEOUT")
    db_pool_recycle: int = Field(default=3600, alias="DB_POOL_RECYCLE")
    
    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    redis_password: str = Field(default="", alias="REDIS_PASSWORD")
    redis_db: int = Field(default=0, alias="REDIS_DB")
    
    # OpenAI
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-3.5-turbo", alias="OPENAI_MODEL")
    embedding_model: str = Field(default="text-embedding-ada-002", alias="EMBEDDING_MODEL")
    
    # Application
    app_name: str = Field(default="RAG Engine", alias="APP_NAME")
    app_version: str = Field(default="1.0.0", alias="APP_VERSION")
    debug: bool = Field(default=False, alias="DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    # API
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    
    # FAISS
    faiss_index_path: str = Field(default="./data/faiss_index", alias="FAISS_INDEX_PATH")
    faiss_index_type: str = Field(default="IndexFlatIP", alias="FAISS_INDEX_TYPE")
    embedding_dimension: int = Field(default=1536, alias="EMBEDDING_DIMENSION")
    
    # Celery
    celery_broker_url: str = Field(default="redis://localhost:6379/0", alias="CELERY_BROKER_URL")
    celery_result_backend: str = Field(default="redis://localhost:6379/0", alias="CELERY_RESULT_BACKEND")
    celery_task_serializer: str = Field(default="json", alias="CELERY_TASK_SERIALIZER")
    celery_accept_content: str = Field(default="json", alias="CELERY_ACCEPT_CONTENT")
    celery_result_serializer: str = Field(default="json", alias="CELERY_RESULT_SERIALIZER")
    
    # Security
    secret_key: str = Field(default="your-secret-key-change-this-in-production", alias="SECRET_KEY")
    algorithm: str = Field(default="HS256", alias="ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # Rate Limiting
    rate_limit_per_minute: int = Field(default=100, alias="RATE_LIMIT_PER_MINUTE")
    rate_limit_burst: int = Field(default=200, alias="RATE_LIMIT_BURST")
    
    # Request Settings
    request_timeout: int = Field(default=30, alias="REQUEST_TIMEOUT")
    max_content_length: int = Field(default=1000000, alias="MAX_CONTENT_LENGTH")
    user_agent: str = Field(default="RAG-Engine/1.0", alias="USER_AGENT")
    
    # Chunking
    chunk_size: int = Field(default=1000, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=200, alias="CHUNK_OVERLAP")
    max_chunks_per_url: int = Field(default=50, alias="MAX_CHUNKS_PER_URL")
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # This allows extra fields to be ignored

settings = Settings()
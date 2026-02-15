from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "reindex-be"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # PostgreSQL
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "reindex"
    POSTGRES_PASSWORD: str = "reindex_secret"
    POSTGRES_DB: str = "reindex_db"
    DATABASE_URL: str = "postgresql+asyncpg://reindex:reindex_secret@localhost:5432/reindex_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Qdrant
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_GRPC_PORT: int = 6334

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "neo4j_secret"

    # AWS Bedrock
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    BEDROCK_LLM_MODEL_ID: str = "anthropic.claude-3-sonnet-20240229-v1:0"
    BEDROCK_EMBEDDING_MODEL_ID: str = "amazon.titan-embed-text-v2:0"
    BEDROCK_EMBEDDING_DIMENSION: int = 1024

    # Model provider (bedrock | openrouter)
    LLM_PROVIDER: Literal["bedrock", "openrouter"] = "bedrock"

    # OpenRouter (when LLM_PROVIDER=openrouter)
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_LLM_MODEL: str = "anthropic/claude-3.5-sonnet"
    OPENROUTER_EMBEDDING_MODEL: str = "openai/text-embedding-3-small"
    OPENROUTER_EMBEDDING_DIMENSION: int | None = None

    # CAG
    CAG_SIMILARITY_THRESHOLD: float = 0.92
    CAG_MAX_CACHE_SIZE: int = 10000

    # Chunking
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    CHUNKING_STRATEGY: str = "sentence"

    # Qdrant Collections
    QDRANT_DENSE_COLLECTION: str = "reindex_dense"
    QDRANT_HYBRID_COLLECTION: str = "reindex_hybrid"

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # Uploads
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 50


@lru_cache
def get_settings() -> Settings:
    return Settings()

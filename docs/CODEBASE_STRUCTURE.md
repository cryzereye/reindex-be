# Codebase structure

Where to find what, and where new code belongs.

## Directory tree (high level)

```
reindex-be/
├── app/
│   ├── main.py              # FastAPI app factory, lifespan, CORS, exception handlers
│   ├── config.py            # Pydantic Settings (env-driven)
│   ├── dependencies.py      # App-level Depends: get_db, get_app_settings
│   ├── exceptions.py        # AppException, NotFoundError, ValidationError, ExternalServiceError, handlers
│   ├── logging_config.py   # structlog setup (dev Console / prod JSON)
│   ├── celery_app.py       # Celery instance, broker, autodiscover_tasks
│   ├── api/
│   │   └── v1/
│   │       ├── router.py    # Mounts health, query, and all module routers under /api/v1
│   │       ├── query.py     # Unified and multi-strategy query dispatch
│   │       └── health.py    # Liveness and readiness (Postgres, Redis, Qdrant, Neo4j)
│   ├── modules/            # Domain modules (see Module template and Module list below)
│   │   ├── document_processing/
│   │   ├── cag/
│   │   ├── dense_rag/
│   │   ├── hybrid_rag/
│   │   └── graph_rag/
│   └── shared/
│       ├── database/      # session, base_model, base_repository
│       ├── schemas/         # common (PaginatedResponse, etc.), query (QueryRequest, QueryResponse)
│       ├── chunking/        # base, sentence, fixed_size
│       ├── bedrock/         # client, embedding_service, llm_service, schemas (Bedrock impl)
│       ├── model_providers/ # protocols (EmbeddingService, LLMService), factory (get_embedding_service, get_llm_service)
│       ├── openrouter/     # client, embedding_service, llm_service (OpenRouter impl)
│       └── parallel/        # executor (ThreadPool for CPU-bound work)
├── alembic/                 # Migrations; env.py imports all models
├── tests/
│   ├── conftest.py          # app, client, mock_bedrock, mock_llm_service, mock_embedding_service
│   └── unit/
│       └── shared/          # Unit tests for shared components
└── pyproject.toml           # Dependencies, Ruff, pytest, mypy
```

## API layer

- **[app/api/v1/router.py](../app/api/v1/router.py)** — Mounts health, query, and module routers under `/api/v1`. Module routers are included with prefixes (e.g. `/documents`, `/query`).
- **[app/api/v1/query.py](../app/api/v1/query.py)** — Implements unified query (`POST /api/v1/query/query`) and multi-strategy query (`POST /api/v1/query/multi`). Dispatches by `QueryStrategy` to the corresponding module service.

## Module template

Each domain module under `app/modules/<name>/` typically has:

| File | Role |
|------|------|
| `router.py` | FastAPI routes; depends on service via `Depends(get_*_service)`. |
| `dependencies.py` | FastAPI `Depends` that build the service (repos, embedding/LLM via model_providers factory, settings). |
| `service.py` | Business logic; orchestrates repos and external clients. |
| `repository.py` or `*_repository.py` | Data access (Postgres) or external store (Qdrant, Neo4j). |
| `schemas.py` | Pydantic request/response models. |
| `models.py` | SQLAlchemy models (if the module owns tables). |
| `exceptions.py` | Domain-specific errors (often subclasses of app exceptions). |

Optional: `parsers/` (e.g. document_processing), `entity_extractor.py` (graph_rag), `sparse_encoder.py` (hybrid_rag).

## Shared

| Path | Purpose |
|------|---------|
| **app/shared/database/** | `session.py` (async engine, session factory, get_async_session), `base_model.py` (Base, UUIDPrimaryKeyMixin, TimestampMixin), `base_repository.py` (generic CRUD). |
| **app/shared/schemas/** | `common.py` (PaginationParams, PaginatedResponse, ErrorResponse, StatusResponse), `query.py` (QueryStrategy, QueryRequest, QueryResponse, SourceDocument, QueryMetadata). |
| **app/shared/chunking/** | `base.py` (TextChunk, ChunkingStrategy), `sentence.py`, `fixed_size.py`. |
| **app/shared/bedrock/** | `client.py` (get_bedrock_client), `embedding_service.py`, `llm_service.py`, `schemas.py` (Bedrock implementation). |
| **app/shared/model_providers/** | `protocols.py` (EmbeddingService, LLMService), `factory.py` (get_embedding_service, get_llm_service from config). |
| **app/shared/openrouter/** | `client.py` (get_openrouter_client), `embedding_service.py`, `llm_service.py` (OpenRouter implementation). |
| **app/shared/parallel/executor.py** | Shared ThreadPoolExecutor for CPU-bound work (e.g. PDF parsing). |

## Module list

| Module | Responsibility | Router prefix / entry |
|--------|----------------|------------------------|
| **document_processing** | Upload, store, and process documents (parse + chunk via Celery). | `/documents` — upload, get, list, chunks, delete. |
| **cag** | Cache-augmented generation: similarity over cached query/answer embeddings in Postgres. | `/query` — CAG query and cache stats. |
| **dense_rag** | Dense RAG: embed chunks, store in Qdrant, query with dense search + LLM. | `/query` — dense query and dense index. |
| **hybrid_rag** | Hybrid RAG: dense + sparse (FastEmbed) in Qdrant, hybrid search + LLM. | `/query` — hybrid query and hybrid index. |
| **graph_rag** | Graph RAG: entities/relations in Neo4j, neighborhood + optional chunks, LLM answer. | No extra prefix — graph-rag routes under api_router. |

When adding a new module or endpoint, follow this layout and register the router in [app/api/v1/router.py](../app/api/v1/router.py). See [CONVENTIONS.md](CONVENTIONS.md) for patterns.

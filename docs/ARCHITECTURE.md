# Architecture

reindex-be is a **FastAPI modular monolith for multi-strategy RAG**: document ingestion plus query over dense, hybrid, graph, and CAG (cache-augmented generation) strategies.

## Tech stack

| Layer | Technology |
|-------|------------|
| Web | FastAPI, Uvicorn |
| Database | SQLAlchemy 2 (async), asyncpg, PostgreSQL, pgvector |
| Cache / broker | Redis |
| Vector store | Qdrant |
| Graph DB | Neo4j |
| Embeddings / LLM | AWS Bedrock or OpenRouter (via `LLM_PROVIDER`) |
| Task queue | Celery (Redis broker) |
| Logging | structlog |
| Config | pydantic-settings |

All env-driven settings are defined in [app/config.py](../app/config.py).

## Request flow

API requests follow: router → dependencies (inject services) → service → repositories or external clients.

```mermaid
flowchart LR
    Client[Client] --> Router[Router]
    Router --> Deps[Dependencies]
    Deps --> Service[Service]
    Service --> Repo[Repository]
    Service --> External[External clients]
    Repo --> DB[(PostgreSQL)]
    External --> Qdrant[Qdrant]
    External --> Neo4j[Neo4j]
    External --> Models[Bedrock or OpenRouter]
```

## Document pipeline

Upload → save file and DB record → Celery task → parse (PDF/DOCX/TXT) → chunk (sentence or fixed) → store chunks in DB. Embeddings are produced per strategy when indexing (e.g. dense/hybrid into Qdrant).

```mermaid
flowchart TB
    Upload[Upload file] --> Validate[Validate extension and size]
    Validate --> CreateDoc[Create Document record PENDING]
    CreateDoc --> SaveFile[Save file to UPLOAD_DIR]
    SaveFile --> Dispatch[Dispatch Celery task]
    Dispatch --> Task[parse_and_chunk_document]
    Task --> Parse[Parse PDF/DOCX/TXT]
    Parse --> Chunk[Chunk text]
    Chunk --> BulkCreate[Bulk create DocumentChunk]
    BulkCreate --> Status[Document status COMPLETED or FAILED]
```

## Query flow

Unified query: `POST /api/v1/query/query` (or strategy-specific endpoints) → unified dispatcher in [app/api/v1/query.py](../app/api/v1/query.py) or direct module → strategy service (CAG / Dense / Hybrid / Graph) → embeddings/LLM (Bedrock or OpenRouter, via `LLM_PROVIDER`) + Qdrant/Neo4j/Postgres → `QueryResponse`.

```mermaid
flowchart TB
    Request[POST /api/v1/query/query] --> Dispatcher[query.py unified_query]
    Dispatcher --> Strategy{QueryStrategy}
    Strategy --> CAG[CAGService]
    Strategy --> Dense[DenseRAGService]
    Strategy --> Hybrid[HybridRAGService]
    Strategy --> Graph[GraphRAGService]
    CAG --> PG[(Postgres pgvector)]
    Dense --> Qdrant[Qdrant]
    Hybrid --> Qdrant
    Graph --> Neo4j[Neo4j]
    CAG --> Models[Bedrock or OpenRouter]
    Dense --> Models
    Hybrid --> Models
    Graph --> Models
    PG --> Response[QueryResponse]
    Qdrant --> Response
    Neo4j --> Response
    Models --> Response
```

## External services and roles

| Service | Role |
|---------|------|
| **PostgreSQL** | Primary data: documents, chunks, CAG query/answer cache (pgvector for similarity). |
| **Redis** | Celery broker and result backend; optional app cache. |
| **Qdrant** | Vector store for dense and hybrid RAG collections. |
| **Neo4j** | Knowledge graph for Graph RAG (entities and relations). |
| **AWS Bedrock** | Embeddings (e.g. Titan) and LLM (e.g. Claude) when `LLM_PROVIDER=bedrock`. |
| **OpenRouter** | Embeddings and LLM (multiple backends) when `LLM_PROVIDER=openrouter`. |
| **Celery** | Async document processing (parse + chunk) after upload. |

For full configuration options, see [app/config.py](../app/config.py) and [docs/DEVELOPMENT.md](DEVELOPMENT.md).

# Development

How to run, test, and migrate so you can execute and verify changes.

## Prerequisites

- **Python 3.14+**
- **Redis** (Celery broker and result backend)
- **PostgreSQL** with **pgvector** (documents, chunks, CAG cache)
- **Qdrant** (dense and hybrid RAG; optional if only using CAG/Graph)
- **Neo4j** (Graph RAG; optional if not using graph strategy)
- **AWS credentials** for Bedrock (when `LLM_PROVIDER=bedrock`) or **OpenRouter API key** (when `LLM_PROVIDER=openrouter`); tests can use mocks

## Install

From project root:

```bash
uv sync
```

Or with pip and dev extras:

```bash
pip install -e ".[dev]"
```

## Environment

Copy `.env.example` to `.env` if it exists; otherwise create `.env` and set variables as needed. All supported options are defined in [app/config.py](../app/config.py). Main variables:

| Variable | Purpose |
|----------|---------|
| `DATABASE_URL` | Async Postgres URL (e.g. `postgresql+asyncpg://user:pass@host:port/db`) |
| `REDIS_URL` | Redis for Celery broker/backend |
| `QDRANT_HOST`, `QDRANT_PORT` | Qdrant server |
| `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` | Neo4j |
| `LLM_PROVIDER` | `bedrock` (default) or `openrouter` — selects embedding and LLM provider for all RAG strategies. |
| `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Bedrock (when `LLM_PROVIDER=bedrock`; or use default credential chain). |
| `BEDROCK_LLM_MODEL_ID`, `BEDROCK_EMBEDDING_MODEL_ID`, `BEDROCK_EMBEDDING_DIMENSION` | Bedrock models (when `LLM_PROVIDER=bedrock`). |
| `OPENROUTER_API_KEY`, `OPENROUTER_LLM_MODEL`, `OPENROUTER_EMBEDDING_MODEL`, `OPENROUTER_EMBEDDING_DIMENSION` | OpenRouter (when `LLM_PROVIDER=openrouter`). |
| `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | Celery |
| `UPLOAD_DIR` | Directory for uploaded files |
| `CHUNKING_STRATEGY`, `CHUNK_SIZE`, `CHUNK_OVERLAP` | Chunking (sentence / fixed) |
| `APP_DEBUG`, `APP_ENV`, `LOG_LEVEL` | App and logging |

## Run API

```bash
uvicorn app.main:create_app --factory --reload
```

Docs (when `APP_DEBUG` is true): `/docs`, `/redoc`.

## Run Celery worker

```bash
celery -A app.celery_app worker -l info
```

Tasks are autodiscovered from `app.modules.document_processing` (and any other modules added to `celery.autodiscover_tasks` in [app/celery_app.py](../app/celery_app.py)).

## Migrations

Create a new revision after changing models:

```bash
alembic revision --autogenerate -m "description"
```

Apply migrations (async engine is used in [alembic/env.py](../alembic/env.py)):

```bash
alembic upgrade head
```

## Tests

```bash
pytest
```

- **asyncio_mode:** `auto` (in [pyproject.toml](../pyproject.toml)).
- **Fixtures:** [tests/conftest.py](../tests/conftest.py) provides `app`, `client`, `settings`, `mock_bedrock_client`, `mock_llm_service`, `mock_embedding_service`.
- **Unit tests:** e.g. under `tests/unit/shared/` for shared components (chunking, bedrock, openrouter, model_providers, etc.).

Run with coverage:

```bash
pytest --cov=app
```

## Linting and typing

- **Ruff:** `ruff check .` (and optionally `ruff format .` if configured).
- **mypy:** `mypy app` (strict, pydantic plugin; see [pyproject.toml](../pyproject.toml)).

For architecture and code layout, see [ARCHITECTURE.md](ARCHITECTURE.md) and [CODEBASE_STRUCTURE.md](CODEBASE_STRUCTURE.md).

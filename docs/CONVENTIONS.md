# Conventions

How code is written so new code stays consistent.

## Dependency injection

- Services are built in each module’s **dependencies.py** using `get_db`, `get_app_settings`, and module-specific factories (repos, embedding/LLM via [app/shared/model_providers/factory.py](../app/shared/model_providers/factory.py), etc.).
- Embedding and LLM services are obtained via `get_embedding_service(settings)` and `get_llm_service(settings)`; type-hint services with the **protocols** (`EmbeddingService`, `LLMService`) from [app/shared/model_providers/protocols.py](../app/shared/model_providers/protocols.py), not concrete Bedrock/OpenRouter classes.
- Routers **only** receive services via `Depends(get_*_service)`; they do not construct services or repos directly.
- App-level dependencies live in [app/dependencies.py](../app/dependencies.py): `get_db`, `get_app_settings`.

## Exceptions

- **App-level:** [app/exceptions.py](../app/exceptions.py) defines `AppException`, `NotFoundError`, `ValidationError`, `ExternalServiceError`. All have `detail`, `status_code`, `error_code`.
- **Domain modules:** Subclass or reuse these in a module `exceptions.py` (e.g. `DocumentNotFoundError`, `UnsupportedFormatError`).
- **Handlers:** `register_exception_handlers(app)` in main registers handlers that return JSON: `detail`, `error_code`, `correlation_id`. Unhandled exceptions return 500 with a generic message.

## Logging

- Use **structlog**: `logger = structlog.get_logger()`.
- Log with **key-value fields** (e.g. `document_id`, `task_id`, `error`), not only messages.
- [app/logging_config.py](../app/logging_config.py) sets dev (Console) vs prod (JSON) and quiets noisy loggers (uvicorn.access, sqlalchemy.engine, neo4j).

## Config

- **Pydantic Settings** in [app/config.py](../app/config.py); all env-driven, no hardcoded secrets.
- `get_settings()` is cached (`@lru_cache`); use `get_app_settings()` via Depends in FastAPI.
- Add new settings as attributes on `Settings` with defaults; use `extra="ignore"` so unknown env vars do not break startup.

## Database

- **Async SQLAlchemy 2** with asyncpg. Session from `get_async_session()`; commit/rollback is handled in the session context in [app/shared/database/session.py](../app/shared/database/session.py).
- **Repositories** extend or use [app/shared/database/base_repository.py](../app/shared/database/base_repository.py) for generic CRUD. Module-specific repos add methods (e.g. `get_with_chunk_count`, `bulk_create`).
- **Models** inherit `Base` from [app/shared/database/base_model.py](../app/shared/database/base_model.py); use `UUIDPrimaryKeyMixin`, `TimestampMixin` where appropriate.
- Use **Mapped[...]** and **mapped_column** for ORM attributes.

## Alembic

- **Import all models** in [alembic/env.py](../alembic/env.py) so migrations see every table (e.g. `Document`, `DocumentChunk`, `QueryCache`).
- Migrations run with the **async** engine; `run_migrations_online()` uses `asyncio.run()`.
- After adding or changing models, run `alembic revision --autogenerate` then `alembic upgrade head`.

## Linting and typing

- **Ruff:** Config in [pyproject.toml](../pyproject.toml) (target Python 3.14, line length 120, select rules).
- **mypy:** Strict mode, pydantic plugin; Python 3.14. Run mypy on the codebase and fix type errors before committing.
- **Python target:** 3.14 (per pyproject.toml).

When adding a new module, mirror the existing module pattern (router → dependencies → service → repository) and reuse shared database, schemas, and Bedrock/chunking utilities. See [CODEBASE_STRUCTURE.md](CODEBASE_STRUCTURE.md) and [FLOWS.md](FLOWS.md).

# reindex-be documentation

Reference docs for the reindex-be codebase so you (or an AI) can continue working on the project without re-exploring the repo from scratch.

## Index

| Document | Purpose |
|----------|---------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | High-level architecture, tech stack, request/document/query flows, external services |
| [CODEBASE_STRUCTURE.md](CODEBASE_STRUCTURE.md) | Directory layout, API layer, module template, shared code, module list |
| [CONVENTIONS.md](CONVENTIONS.md) | Dependency injection, exceptions, logging, config, DB, Alembic, linting |
| [FLOWS.md](FLOWS.md) | Step-by-step flows: document pipeline, unified query, Dense/Hybrid/Graph RAG, CAG |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Prerequisites, install, env, run API/Celery, migrations, tests |

Start with **ARCHITECTURE** and **CODEBASE_STRUCTURE** for orientation; use **CONVENTIONS** when writing code and **FLOWS** when tracing behavior; use **DEVELOPMENT** to run and test.

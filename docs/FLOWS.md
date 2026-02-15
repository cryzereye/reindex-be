# Flows

Step-by-step flows for the main features so you can trace code paths.

## Document upload and processing

1. **Request:** `POST /api/v1/documents/upload` with multipart file.
2. **Handler:** [app/modules/document_processing/router.py](../app/modules/document_processing/router.py) → `DocumentService.initiate_processing` (injected via Depends).
3. **Service:** [app/modules/document_processing/service.py](../app/modules/document_processing/service.py) — validate extension (PDF/DOCX/TXT) and size (MAX_UPLOAD_SIZE_MB); create `Document` with status PENDING; save file to `UPLOAD_DIR`; update `file_path` on document; dispatch Celery task `parse_and_chunk_document.delay(document_id)`; return 202 with `document_id`, `status`, `task_id`.
4. **Celery task:** [app/modules/document_processing/tasks.py](../app/modules/document_processing/tasks.py) — load document; set status PROCESSING; parse via parsers in [app/modules/document_processing/parsers/](../app/modules/document_processing/parsers/) (PDF, DOCX, TXT); chunk via [app/shared/chunking/](../app/shared/chunking/) (sentence or fixed per CHUNKING_STRATEGY); bulk_create `DocumentChunk`; set status COMPLETED (or FAILED and retry on error).
5. **Parsers:** Base in `parsers/base.py`; implementations in `pdf_parser.py`, `docx_parser.py`, `txt_parser.py`.
6. **Chunking:** Strategy from config (`sentence` or `fixed`); chunk size and overlap from CHUNK_SIZE, CHUNK_OVERLAP.

## Unified query

1. **Request:** `POST /api/v1/query/query` with body `QueryRequest(query, strategy, top_k)`.
2. **Handler:** [app/api/v1/query.py](../app/api/v1/query.py) — `unified_query` switches on `QueryStrategy` (CAG, DENSE, HYBRID, GRAPH), gets the corresponding service via that module’s dependency, calls its `query` with the appropriate request schema, returns `QueryResponse(answer, sources, metadata)`.
3. **Multi-strategy:** `POST /api/v1/query/multi` with optional `strategies` runs multiple strategies in parallel via `asyncio.TaskGroup` and returns a list of `QueryResponse`.

## Dense RAG

- **Query:** [app/modules/dense_rag/service.py](../app/modules/dense_rag/service.py) — embed query with Bedrock; search Qdrant with query vector (top_k, score_threshold); build context from hit payloads; call Bedrock LLM with RAG system prompt; return `QueryResponse` with sources and metadata (strategy DENSE).
- **Index:** `POST /api/v1/query/dense/index` with `DenseIndexRequest(document_ids)`. Service loads chunks from `ChunkRepository` per document; `embed_batch` (Bedrock); build Qdrant points (id, vector, payload: content, document_id, chunk_id, chunk_index); upsert to Qdrant dense collection. See [app/modules/dense_rag/qdrant_repository.py](../app/modules/dense_rag/qdrant_repository.py).

## Hybrid RAG

- **Query:** [app/modules/hybrid_rag/service.py](../app/modules/hybrid_rag/service.py) — generate dense embedding (Bedrock) and sparse embedding (SparseEncoder / FastEmbed) in parallel; hybrid search in Qdrant; build context; Bedrock LLM; return `QueryResponse` (strategy HYBRID).
- **Index:** Similar to dense but with dense + sparse vectors per chunk; upsert to hybrid collection.

## Graph RAG

- **Query:** [app/modules/graph_rag/service.py](../app/modules/graph_rag/service.py) — use LLM to extract key entities from the user query (ENTITY_EXTRACTION_PROMPT); fetch neighborhood from Neo4j for those entities (entities + relations); optionally retrieve relevant chunks; build knowledge-graph context; call Bedrock LLM with RAG_SYSTEM_PROMPT; return `QueryResponse` (strategy GRAPH).
- **Indexing (graph):** Entities and relations are built from documents (e.g. via entity extractor) and stored in Neo4j; see [app/modules/graph_rag/entity_extractor.py](../app/modules/graph_rag/entity_extractor.py) and [app/modules/graph_rag/neo4j_repository.py](../app/modules/graph_rag/neo4j_repository.py).

## CAG (cache-augmented generation)

- **Query:** [app/modules/cag/service.py](../app/modules/cag/service.py) — embed query; in parallel, search cached query embeddings and cached answer embeddings (Postgres/pgvector) with similarity threshold; if a query match exists, return cached answer (cache hit); else if answer match exists, can use or regenerate; on cache miss, call Bedrock LLM, then cache query + answer embeddings and text.
- **Storage:** [app/modules/cag/repository.py](../app/modules/cag/repository.py) (CacheRepository) and [app/modules/cag/models.py](../app/modules/cag/models.py) (QueryCache) store query/answer text and embeddings for similarity search.

For API entry points and module wiring, see [app/api/v1/router.py](../app/api/v1/router.py) and [CODEBASE_STRUCTURE.md](CODEBASE_STRUCTURE.md).

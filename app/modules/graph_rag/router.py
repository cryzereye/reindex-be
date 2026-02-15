from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.modules.graph_rag.dependencies import get_graph_rag_service
from app.modules.graph_rag.schemas import (
    EntityCreate,
    EntityResponse,
    GraphQueryRequest,
    RelationCreate,
    RelationResponse,
)
from app.modules.graph_rag.service import GraphRAGService
from app.shared.schemas.common import StatusResponse
from app.shared.schemas.query import QueryResponse

router = APIRouter()


# Query
@router.post("/query/graph", response_model=QueryResponse)
async def graph_query(
    request: GraphQueryRequest,
    service: GraphRAGService = Depends(get_graph_rag_service),
) -> QueryResponse:
    return await service.query(request)


# Document ingestion
@router.post("/graph/ingest/{document_id}")
async def ingest_document(
    document_id: UUID,
    service: GraphRAGService = Depends(get_graph_rag_service),
) -> dict[str, object]:
    return await service.ingest_document(document_id)


# Entity CRUD
@router.post("/graph/entities", response_model=EntityResponse, status_code=201)
async def create_entity(
    entity: EntityCreate,
    service: GraphRAGService = Depends(get_graph_rag_service),
) -> EntityResponse:
    return await service.create_entity(entity)


@router.get("/graph/entities", response_model=list[EntityResponse])
async def list_entities(
    name: str | None = Query(None),
    entity_type: str | None = Query(None, alias="type"),
    service: GraphRAGService = Depends(get_graph_rag_service),
) -> list[EntityResponse]:
    return await service.search_entities(name=name, entity_type=entity_type)


@router.get("/graph/entities/{entity_id}", response_model=EntityResponse)
async def get_entity(
    entity_id: str,
    service: GraphRAGService = Depends(get_graph_rag_service),
) -> EntityResponse:
    return await service.get_entity(entity_id)


@router.delete("/graph/entities/{entity_id}", response_model=StatusResponse)
async def delete_entity(
    entity_id: str,
    service: GraphRAGService = Depends(get_graph_rag_service),
) -> StatusResponse:
    await service.delete_entity(entity_id)
    return StatusResponse(status="ok", message="Entity deleted")


# Relation CRUD
@router.post("/graph/relations", response_model=RelationResponse, status_code=201)
async def create_relation(
    relation: RelationCreate,
    service: GraphRAGService = Depends(get_graph_rag_service),
) -> RelationResponse:
    return await service.create_relation(relation)


@router.get("/graph/relations", response_model=list[RelationResponse])
async def list_relations(
    service: GraphRAGService = Depends(get_graph_rag_service),
) -> list[RelationResponse]:
    return await service.get_relations()


@router.delete("/graph/relations/{relation_id}", response_model=StatusResponse)
async def delete_relation(
    relation_id: str,
    service: GraphRAGService = Depends(get_graph_rag_service),
) -> StatusResponse:
    await service.delete_relation(relation_id)
    return StatusResponse(status="ok", message="Relation deleted")

from pydantic import BaseModel, Field


class GraphQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    max_hops: int = Field(2, ge=1, le=5)
    top_k_entities: int = Field(5, ge=1, le=20)


class EntityCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=500)
    type: str = Field(..., min_length=1, max_length=200)
    properties: dict[str, object] = {}


class EntityResponse(BaseModel):
    id: str
    name: str
    type: str
    properties: dict[str, object] = {}


class RelationCreate(BaseModel):
    source_entity_id: str
    target_entity_id: str
    relation_type: str = Field(..., min_length=1, max_length=200)
    properties: dict[str, object] = {}


class RelationResponse(BaseModel):
    id: str
    source: EntityResponse
    target: EntityResponse
    relation_type: str
    properties: dict[str, object] = {}


class GraphContext(BaseModel):
    entities: list[EntityResponse] = []
    relations: list[RelationResponse] = []
    subgraph_text: str = ""

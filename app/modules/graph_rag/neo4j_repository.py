import structlog
from neo4j import AsyncDriver

from app.exceptions import ExternalServiceError
from app.modules.graph_rag.schemas import EntityCreate, EntityResponse, GraphContext, RelationCreate, RelationResponse

logger = structlog.get_logger()


class Neo4jRepository:
    def __init__(self, driver: AsyncDriver) -> None:
        self.driver = driver

    async def create_entity(self, entity: EntityCreate) -> EntityResponse:
        """Create or merge an entity node."""
        try:
            async with self.driver.session() as session:
                result = await session.run(
                    """
                    MERGE (e:Entity {name: $name, type: $type})
                    ON CREATE SET e.properties = $properties
                    ON MATCH SET e.properties = e.properties + $properties
                    RETURN elementId(e) AS id, e.name AS name, e.type AS type, e.properties AS properties
                    """,
                    name=entity.name,
                    type=entity.type,
                    properties=entity.properties,
                )
                record = await result.single()
                if not record:
                    raise ExternalServiceError("Failed to create entity")
                return EntityResponse(
                    id=record["id"],
                    name=record["name"],
                    type=record["type"],
                    properties=record["properties"] or {},
                )
        except ExternalServiceError:
            raise
        except Exception as e:
            raise ExternalServiceError(f"Neo4j create entity failed: {e}") from e

    async def get_entity(self, entity_id: str) -> EntityResponse | None:
        try:
            async with self.driver.session() as session:
                result = await session.run(
                    """
                    MATCH (e:Entity)
                    WHERE elementId(e) = $entity_id
                    RETURN elementId(e) AS id, e.name AS name, e.type AS type, e.properties AS properties
                    """,
                    entity_id=entity_id,
                )
                record = await result.single()
                if not record:
                    return None
                return EntityResponse(
                    id=record["id"],
                    name=record["name"],
                    type=record["type"],
                    properties=record["properties"] or {},
                )
        except Exception as e:
            raise ExternalServiceError(f"Neo4j get entity failed: {e}") from e

    async def search_entities(
        self, name: str | None = None, entity_type: str | None = None, limit: int = 20
    ) -> list[EntityResponse]:
        try:
            conditions = []
            params: dict[str, object] = {"limit": limit}

            if name:
                conditions.append("toLower(e.name) CONTAINS toLower($name)")
                params["name"] = name
            if entity_type:
                conditions.append("e.type = $entity_type")
                params["entity_type"] = entity_type

            where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            async with self.driver.session() as session:
                result = await session.run(
                    f"""
                    MATCH (e:Entity)
                    {where_clause}
                    RETURN elementId(e) AS id, e.name AS name, e.type AS type, e.properties AS properties
                    LIMIT $limit
                    """,
                    **params,
                )
                records = await result.data()
                return [
                    EntityResponse(
                        id=r["id"],
                        name=r["name"],
                        type=r["type"],
                        properties=r["properties"] or {},
                    )
                    for r in records
                ]
        except Exception as e:
            raise ExternalServiceError(f"Neo4j search entities failed: {e}") from e

    async def create_relation(self, relation: RelationCreate) -> RelationResponse:
        try:
            # Sanitize relation type for Cypher (must be uppercase, no spaces)
            rel_type = relation.relation_type.upper().replace(" ", "_")

            async with self.driver.session() as session:
                result = await session.run(
                    f"""
                    MATCH (s:Entity), (t:Entity)
                    WHERE elementId(s) = $source_id AND elementId(t) = $target_id
                    MERGE (s)-[r:{rel_type}]->(t)
                    ON CREATE SET r.properties = $properties
                    RETURN elementId(r) AS id,
                           elementId(s) AS source_id, s.name AS source_name, s.type AS source_type, s.properties AS source_props,
                           elementId(t) AS target_id, t.name AS target_name, t.type AS target_type, t.properties AS target_props,
                           type(r) AS relation_type, r.properties AS rel_props
                    """,
                    source_id=relation.source_entity_id,
                    target_id=relation.target_entity_id,
                    properties=relation.properties,
                )
                record = await result.single()
                if not record:
                    raise ExternalServiceError("Failed to create relation (entities not found)")

                return RelationResponse(
                    id=record["id"],
                    source=EntityResponse(
                        id=record["source_id"],
                        name=record["source_name"],
                        type=record["source_type"],
                        properties=record["source_props"] or {},
                    ),
                    target=EntityResponse(
                        id=record["target_id"],
                        name=record["target_name"],
                        type=record["target_type"],
                        properties=record["target_props"] or {},
                    ),
                    relation_type=record["relation_type"],
                    properties=record["rel_props"] or {},
                )
        except ExternalServiceError:
            raise
        except Exception as e:
            raise ExternalServiceError(f"Neo4j create relation failed: {e}") from e

    async def get_relations(self, limit: int = 50) -> list[RelationResponse]:
        try:
            async with self.driver.session() as session:
                result = await session.run(
                    """
                    MATCH (s:Entity)-[r]->(t:Entity)
                    RETURN elementId(r) AS id,
                           elementId(s) AS source_id, s.name AS source_name, s.type AS source_type, s.properties AS source_props,
                           elementId(t) AS target_id, t.name AS target_name, t.type AS target_type, t.properties AS target_props,
                           type(r) AS relation_type, r.properties AS rel_props
                    LIMIT $limit
                    """,
                    limit=limit,
                )
                records = await result.data()
                return [
                    RelationResponse(
                        id=r["id"],
                        source=EntityResponse(
                            id=r["source_id"], name=r["source_name"], type=r["source_type"],
                            properties=r["source_props"] or {},
                        ),
                        target=EntityResponse(
                            id=r["target_id"], name=r["target_name"], type=r["target_type"],
                            properties=r["target_props"] or {},
                        ),
                        relation_type=r["relation_type"],
                        properties=r["rel_props"] or {},
                    )
                    for r in records
                ]
        except Exception as e:
            raise ExternalServiceError(f"Neo4j get relations failed: {e}") from e

    async def traverse(self, entity_ids: list[str], max_hops: int = 2) -> GraphContext:
        """Traverse the graph from given entities up to max_hops."""
        try:
            async with self.driver.session() as session:
                result = await session.run(
                    """
                    MATCH (start:Entity)
                    WHERE elementId(start) IN $entity_ids
                    CALL {
                        WITH start
                        MATCH path = (start)-[*1..""" + str(max_hops) + """]->(connected:Entity)
                        RETURN connected, relationships(path) AS rels, nodes(path) AS path_nodes
                    }
                    WITH COLLECT(DISTINCT connected) AS all_connected,
                         COLLECT(rels) AS all_rels,
                         COLLECT(path_nodes) AS all_paths
                    RETURN all_connected, all_rels, all_paths
                    """,
                    entity_ids=entity_ids,
                )
                record = await result.single()

                entities: list[EntityResponse] = []
                relations: list[RelationResponse] = []
                seen_entity_ids: set[str] = set()
                seen_rel_ids: set[str] = set()

                if record:
                    # Extract unique entities from paths
                    for path_nodes in record.get("all_paths", []):
                        for node in path_nodes:
                            eid = node.element_id
                            if eid not in seen_entity_ids:
                                seen_entity_ids.add(eid)
                                entities.append(EntityResponse(
                                    id=eid,
                                    name=node.get("name", ""),
                                    type=node.get("type", ""),
                                    properties=dict(node) if node else {},
                                ))

                    # Extract unique relations
                    for rels in record.get("all_rels", []):
                        for rel in rels:
                            rid = rel.element_id
                            if rid not in seen_rel_ids:
                                seen_rel_ids.add(rid)

                # Build subgraph text
                text_parts = []
                for entity in entities:
                    text_parts.append(f"[{entity.type}] {entity.name}")
                for rel in relations:
                    text_parts.append(
                        f"{rel.source.name} --{rel.relation_type}--> {rel.target.name}"
                    )

                return GraphContext(
                    entities=entities,
                    relations=relations,
                    subgraph_text="\n".join(text_parts),
                )
        except Exception as e:
            raise ExternalServiceError(f"Neo4j traverse failed: {e}") from e

    async def delete_entity(self, entity_id: str) -> None:
        try:
            async with self.driver.session() as session:
                await session.run(
                    """
                    MATCH (e:Entity)
                    WHERE elementId(e) = $entity_id
                    DETACH DELETE e
                    """,
                    entity_id=entity_id,
                )
        except Exception as e:
            raise ExternalServiceError(f"Neo4j delete entity failed: {e}") from e

    async def delete_relation(self, relation_id: str) -> None:
        try:
            async with self.driver.session() as session:
                await session.run(
                    """
                    MATCH ()-[r]->()
                    WHERE elementId(r) = $relation_id
                    DELETE r
                    """,
                    relation_id=relation_id,
                )
        except Exception as e:
            raise ExternalServiceError(f"Neo4j delete relation failed: {e}") from e

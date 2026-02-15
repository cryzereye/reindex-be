# Neo4j doesn't use SQLAlchemy models.
# This file defines the node/relationship labels and property schemas used in Cypher queries.

# Node labels
ENTITY_LABEL = "Entity"

# Relationship type prefix (dynamic: relation_type from extraction)
# e.g., (:Entity)-[:WORKS_FOR]->(:Entity)

# Property keys on Entity nodes
ENTITY_PROPS = {
    "name": str,
    "type": str,
    "document_id": str,  # source document
    "chunk_id": str,  # source chunk
}

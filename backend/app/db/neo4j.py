"""Neo4j database client and operations."""

from typing import Any

from neo4j import GraphDatabase, Driver

from app.config import get_settings

settings = get_settings()

# Global driver instance
neo4j_driver: Driver = GraphDatabase.driver(
    settings.neo4j_uri,
    auth=(settings.neo4j_user, settings.neo4j_password),
)


class GraphService:
    """Service for Neo4j graph operations."""

    def __init__(self, driver: Driver):
        self.driver = driver

    async def get_schema(self) -> dict[str, Any]:
        """Get the graph database schema."""
        with self.driver.session() as session:
            # Get node labels and their properties
            labels_result = session.run(
                "CALL db.labels() YIELD label RETURN label"
            )
            labels = [record["label"] for record in labels_result]

            # Get relationship types
            rel_result = session.run(
                "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType"
            )
            relationships = [record["relationshipType"] for record in rel_result]

            # Get property keys
            props_result = session.run(
                "CALL db.propertyKeys() YIELD propertyKey RETURN propertyKey"
            )
            properties = [record["propertyKey"] for record in props_result]

            return {
                "node_labels": labels,
                "relationship_types": relationships,
                "property_keys": properties,
            }

    async def explore_neighborhood(
        self,
        entity_name: str,
        entity_type: str,
        depth: int,
    ) -> dict[str, Any]:
        """Explore the neighborhood of an entity."""
        with self.driver.session() as session:
            # Build query based on entity type
            if entity_type == "Person":
                match_clause = "MATCH (n:Person {name: $name})"
            elif entity_type == "Movie":
                match_clause = "MATCH (n:Movie {title: $name})"
            else:
                match_clause = f"MATCH (n:{entity_type} {{name: $name}})"

            query = f"""
            {match_clause}
            CALL apoc.path.subgraphAll(n, {{
                maxLevel: $depth,
                limit: 50
            }})
            YIELD nodes, relationships
            RETURN nodes, relationships
            """

            try:
                result = session.run(query, name=entity_name, depth=depth)
                record = result.single()

                if not record:
                    return {"nodes": [], "relationships": []}

                nodes = [
                    {
                        "id": str(node.element_id),
                        "labels": list(node.labels),
                        "properties": dict(node),
                    }
                    for node in record["nodes"]
                ]

                relationships = [
                    {
                        "id": str(rel.element_id),
                        "type": rel.type,
                        "start_node": str(rel.start_node.element_id),
                        "end_node": str(rel.end_node.element_id),
                        "properties": dict(rel),
                    }
                    for rel in record["relationships"]
                ]

                return {"nodes": nodes, "relationships": relationships}
            except Exception:
                # APOC might not be installed, use simpler query
                simple_query = f"""
                {match_clause}
                OPTIONAL MATCH (n)-[r]-(connected)
                RETURN n, collect(DISTINCT r) as rels, collect(DISTINCT connected) as connected_nodes
                LIMIT 50
                """
                result = session.run(simple_query, name=entity_name)
                record = result.single()

                if not record:
                    return {"nodes": [], "relationships": []}

                nodes = []
                if record["n"]:
                    main_node = record["n"]
                    nodes.append({
                        "id": str(main_node.element_id),
                        "labels": list(main_node.labels),
                        "properties": dict(main_node),
                    })

                for node in record["connected_nodes"]:
                    if node:
                        nodes.append({
                            "id": str(node.element_id),
                            "labels": list(node.labels),
                            "properties": dict(node),
                        })

                relationships = []
                for rel in record["rels"]:
                    if rel:
                        relationships.append({
                            "id": str(rel.element_id),
                            "type": rel.type,
                            "start_node": str(rel.start_node.element_id),
                            "end_node": str(rel.end_node.element_id),
                            "properties": dict(rel),
                        })

                return {"nodes": nodes, "relationships": relationships}

    async def get_stats(self) -> dict[str, Any]:
        """Get statistics about the graph database."""
        with self.driver.session() as session:
            # Count nodes by label
            label_counts = {}
            labels_result = session.run("CALL db.labels() YIELD label RETURN label")
            for record in labels_result:
                label = record["label"]
                count_result = session.run(
                    f"MATCH (n:{label}) RETURN count(n) as count"
                )
                label_counts[label] = count_result.single()["count"]

            # Count relationships by type
            rel_counts = {}
            rel_result = session.run(
                "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType"
            )
            for record in rel_result:
                rel_type = record["relationshipType"]
                count_result = session.run(
                    f"MATCH ()-[r:{rel_type}]->() RETURN count(r) as count"
                )
                rel_counts[rel_type] = count_result.single()["count"]

            return {
                "node_counts": label_counts,
                "relationship_counts": rel_counts,
                "total_nodes": sum(label_counts.values()),
                "total_relationships": sum(rel_counts.values()),
            }

    def execute_cypher(self, query: str, params: dict = None) -> list[dict]:
        """Execute a Cypher query and return results."""
        with self.driver.session() as session:
            result = session.run(query, params or {})
            return [dict(record) for record in result]

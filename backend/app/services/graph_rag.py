"""Graph RAG service implementation."""

import json
import time
from typing import Any, AsyncGenerator

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_anthropic import ChatAnthropic
from neo4j import Driver

from app.models.schemas import GraphRAGResponse, GraphData, GraphNode, GraphRelationship
from app.services.cypher_generator import CypherGeneratorService
from app.prompts.graph_rag import GRAPH_RAG_SYSTEM_PROMPT


class GraphRAGService:
    """Graph-based RAG implementation using Neo4j."""

    def __init__(
        self,
        driver: Driver,
        llm: ChatAnthropic,
        cypher_generator: CypherGeneratorService,
    ):
        self.driver = driver
        self.llm = llm
        self.cypher_generator = cypher_generator

    async def query(self, user_query: str) -> GraphRAGResponse:
        """Execute a Graph RAG query."""
        start_time = time.time()

        # 1. Generate Cypher query from natural language
        cypher_result = await self.cypher_generator.generate(user_query)
        cypher_query = cypher_result["cypher"]
        entities = cypher_result.get("entities", [])

        # 2. Execute Cypher query
        graph_results = self._execute_cypher(cypher_query)

        # 3. Format graph data
        graph_data = self._format_graph_data(graph_results)

        # 4. Format context for LLM
        context = self._format_graph_context(graph_results, entities)

        # 5. Generate response
        answer = await self._generate_response(user_query, context, cypher_query)

        # 6. Extract paths if present
        paths = self._extract_paths(graph_results)

        latency_ms = (time.time() - start_time) * 1000

        return GraphRAGResponse(
            query=user_query,
            answer=answer,
            cypher_query=cypher_query,
            graph_data=graph_data,
            traversed_paths=paths,
            retrieval_method="graph",
            latency_ms=latency_ms,
        )

    async def stream_query(self, user_query: str) -> AsyncGenerator[dict, None]:
        """Stream a Graph RAG query response."""
        start_time = time.time()

        # 1. Generate Cypher query
        cypher_result = await self.cypher_generator.generate(user_query)
        cypher_query = cypher_result["cypher"]
        entities = cypher_result.get("entities", [])

        # Send cypher event
        yield {
            "event": "cypher",
            "data": json.dumps({"cypher": cypher_query, "entities": entities}),
        }

        # 2. Execute Cypher query
        graph_results = self._execute_cypher(cypher_query)

        # 3. Format graph data and context
        graph_data = self._format_graph_data(graph_results)
        context = self._format_graph_context(graph_results, entities)

        # 4. Send graph event with both visualization data and context for evaluation
        yield {
            "event": "graph",
            "data": json.dumps({
                "nodes": [node.model_dump() for node in graph_data.nodes],
                "relationships": [rel.model_dump() for rel in graph_data.relationships],
                "context": context,  # Include formatted context for evaluation
            }),
        }

        # 5. Stream response
        messages = [
            SystemMessage(content=GRAPH_RAG_SYSTEM_PROMPT),
            HumanMessage(
                content=f"Cypher Query: {cypher_query}\n\n"
                f"Graph Results:\n{context}\n\n"
                f"Question: {user_query}"
            ),
        ]

        try:
            async for chunk in self.llm.astream(messages):
                if chunk.content:
                    yield {
                        "event": "token",
                        "data": json.dumps({"content": chunk.content}),
                    }
        except Exception as e:
            yield {
                "event": "error",
                "data": json.dumps({"error": str(e)}),
            }

        latency_ms = (time.time() - start_time) * 1000

        # Send completion event
        yield {
            "event": "complete",
            "data": json.dumps({"latency_ms": latency_ms}),
        }

    def _execute_cypher(self, query: str) -> list[dict]:
        """Execute a Cypher query and return results."""
        try:
            with self.driver.session() as session:
                result = session.run(query)
                records = []
                for record in result:
                    record_dict = {}
                    for key in record.keys():
                        value = record[key]
                        record_dict[key] = self._serialize_neo4j_value(value)
                    records.append(record_dict)
                return records
        except Exception as e:
            # Return error info that can be handled gracefully
            return [{"error": str(e), "query": query}]

    def _serialize_neo4j_value(self, value: Any) -> Any:
        """Serialize Neo4j values to JSON-compatible format."""
        if hasattr(value, "labels"):  # Node
            return {
                "id": str(value.element_id),
                "labels": list(value.labels),
                "properties": dict(value),
            }
        elif hasattr(value, "type"):  # Relationship
            return {
                "id": str(value.element_id),
                "type": value.type,
                "start_node": str(value.start_node.element_id),
                "end_node": str(value.end_node.element_id),
                "properties": dict(value),
            }
        elif isinstance(value, list):
            return [self._serialize_neo4j_value(v) for v in value]
        else:
            return value

    def _format_graph_data(self, results: list[dict]) -> GraphData:
        """Format query results into GraphData structure."""
        nodes = []
        relationships = []
        seen_node_ids = set()
        seen_rel_ids = set()

        for record in results:
            for key, value in record.items():
                if isinstance(value, dict):
                    if "labels" in value and value.get("id") not in seen_node_ids:
                        seen_node_ids.add(value["id"])
                        nodes.append(
                            GraphNode(
                                id=value["id"],
                                labels=value["labels"],
                                properties=value.get("properties", {}),
                            )
                        )
                    elif "type" in value and "start_node" in value:
                        if value.get("id") not in seen_rel_ids:
                            seen_rel_ids.add(value["id"])
                            relationships.append(
                                GraphRelationship(
                                    id=value["id"],
                                    type=value["type"],
                                    start_node=value["start_node"],
                                    end_node=value["end_node"],
                                    properties=value.get("properties", {}),
                                )
                            )
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict):
                            if "labels" in item and item.get("id") not in seen_node_ids:
                                seen_node_ids.add(item["id"])
                                nodes.append(
                                    GraphNode(
                                        id=item["id"],
                                        labels=item["labels"],
                                        properties=item.get("properties", {}),
                                    )
                                )

        return GraphData(nodes=nodes, relationships=relationships)

    def _format_graph_context(
        self, results: list[dict], entities: list[str]
    ) -> str:
        """Format graph results into context string for LLM."""
        if not results:
            return "No results found in the graph database."

        if results and "error" in results[0]:
            return f"Query error: {results[0]['error']}"

        context_parts = []

        for i, record in enumerate(results[:20], 1):  # Limit to 20 records
            record_str = self._format_record(record)
            context_parts.append(f"Result {i}:\n{record_str}")

        if len(results) > 20:
            context_parts.append(f"\n... and {len(results) - 20} more results")

        return "\n\n".join(context_parts)

    def _format_record(self, record: dict) -> str:
        """Format a single record for context."""
        parts = []
        for key, value in record.items():
            if isinstance(value, dict):
                if "labels" in value:
                    # It's a node
                    props = value.get("properties", {})
                    name = props.get("name") or props.get("title") or value.get("id")
                    parts.append(f"  {key}: {value['labels'][0]} '{name}'")
                elif "type" in value:
                    # It's a relationship
                    parts.append(f"  {key}: [{value['type']}]")
                else:
                    parts.append(f"  {key}: {value}")
            elif isinstance(value, list):
                if value and isinstance(value[0], dict) and "labels" in value[0]:
                    # List of nodes
                    names = [
                        v.get("properties", {}).get("name")
                        or v.get("properties", {}).get("title")
                        for v in value
                    ]
                    parts.append(f"  {key}: {', '.join(filter(None, names))}")
                else:
                    parts.append(f"  {key}: {value}")
            else:
                parts.append(f"  {key}: {value}")
        return "\n".join(parts)

    def _extract_paths(self, results: list[dict]) -> list[list[str]]:
        """Extract path information from results."""
        paths = []
        for record in results:
            for key, value in record.items():
                if isinstance(value, list) and all(
                    isinstance(v, dict) and ("labels" in v or "type" in v)
                    for v in value
                ):
                    path = []
                    for item in value:
                        if "labels" in item:
                            props = item.get("properties", {})
                            name = props.get("name") or props.get("title")
                            path.append(f"{item['labels'][0]}:{name}")
                        elif "type" in item:
                            path.append(f"-[{item['type']}]->")
                    if path:
                        paths.append(path)
        return paths

    async def _generate_response(
        self, query: str, context: str, cypher_query: str
    ) -> str:
        """Generate LLM response with graph context."""
        messages = [
            SystemMessage(content=GRAPH_RAG_SYSTEM_PROMPT),
            HumanMessage(
                content=f"Cypher Query Used: {cypher_query}\n\n"
                f"Graph Results:\n{context}\n\n"
                f"Question: {query}"
            ),
        ]

        response = await self.llm.ainvoke(messages)
        return response.content

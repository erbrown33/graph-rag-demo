"""Cypher query generation from natural language."""

import json
import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_anthropic import ChatAnthropic

from app.prompts.cypher_generation import CYPHER_GENERATION_PROMPT, ENTITY_EXTRACTION_PROMPT


class CypherGeneratorService:
    """Service for generating Cypher queries from natural language."""

    GRAPH_SCHEMA = """
    Node Labels:
    - Person: id (String), name (String), birthYear (Integer), deathYear (Integer), primaryProfession (List[String])
    - Movie: id (String), title (String), originalTitle (String), year (Integer), runtime (Integer), rating (Float), votes (Integer), type (String)
    - Genre: name (String)

    Relationships:
    - (Person)-[:ACTED_IN {characters: List[String], ordering: Integer}]->(Movie)
    - (Person)-[:DIRECTED]->(Movie)
    - (Person)-[:WROTE]->(Movie)
    - (Person)-[:PRODUCED]->(Movie)
    - (Movie)-[:HAS_GENRE]->(Genre)

    Indexes:
    - Person.name (for lookups by name)
    - Movie.title (for lookups by title)
    - Movie.year (for filtering by year)
    """

    def __init__(self, llm: ChatAnthropic):
        self.llm = llm

    async def generate(self, user_query: str) -> dict[str, Any]:
        """Generate a Cypher query from natural language.

        Returns:
            dict with 'cypher' (the query) and 'entities' (extracted entities)
        """
        # 1. Extract entities from the query
        entities = await self._extract_entities(user_query)

        # 2. Generate Cypher query
        cypher = await self._generate_cypher(user_query, entities)

        return {
            "cypher": cypher,
            "entities": entities,
        }

    async def _extract_entities(self, query: str) -> list[str]:
        """Extract named entities from the query."""
        messages = [
            SystemMessage(content=ENTITY_EXTRACTION_PROMPT),
            HumanMessage(content=query),
        ]

        response = await self.llm.ainvoke(messages)
        content = response.content.strip()

        # Parse JSON response
        try:
            # Find JSON in response
            json_match = re.search(r'\{[^}]+\}', content, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                entities = []
                entities.extend(data.get("persons", []))
                entities.extend(data.get("movies", []))
                entities.extend(data.get("genres", []))
                return entities
        except json.JSONDecodeError:
            pass

        # Fallback: extract quoted strings
        quoted = re.findall(r'"([^"]+)"', query)
        return quoted if quoted else []

    async def _generate_cypher(self, query: str, entities: list[str]) -> str:
        """Generate Cypher query from natural language."""
        prompt = CYPHER_GENERATION_PROMPT.format(
            schema=self.GRAPH_SCHEMA,
            user_query=query,
            entities=", ".join(entities) if entities else "None identified",
        )

        messages = [
            SystemMessage(content=prompt),
            HumanMessage(content=f"Generate a Cypher query for: {query}"),
        ]

        response = await self.llm.ainvoke(messages)
        content = response.content.strip()

        # Extract Cypher from response (handle markdown code blocks)
        cypher = self._extract_cypher_from_response(content)

        # Validate basic syntax
        cypher = self._validate_and_fix_cypher(cypher)

        return cypher

    def _extract_cypher_from_response(self, response: str) -> str:
        """Extract Cypher query from LLM response."""
        # Check for code block
        code_block_match = re.search(
            r'```(?:cypher)?\s*(.*?)\s*```', response, re.DOTALL | re.IGNORECASE
        )
        if code_block_match:
            return code_block_match.group(1).strip()

        # Look for MATCH/RETURN pattern
        cypher_match = re.search(
            r'(MATCH\s+.*?RETURN\s+[^;]+)', response, re.DOTALL | re.IGNORECASE
        )
        if cypher_match:
            return cypher_match.group(1).strip()

        # Return as-is if it looks like Cypher
        if "MATCH" in response.upper() or "RETURN" in response.upper():
            return response.strip()

        # Fallback query
        return "MATCH (n) RETURN n LIMIT 10"

    def _validate_and_fix_cypher(self, cypher: str) -> str:
        """Validate and fix common Cypher issues."""
        # Remove any trailing semicolons
        cypher = cypher.rstrip(";").strip()

        # Ensure RETURN clause exists
        if "RETURN" not in cypher.upper():
            # Try to add a sensible RETURN
            if "MATCH" in cypher.upper():
                cypher += " RETURN *"

        # Add LIMIT if not present (safety measure)
        if "LIMIT" not in cypher.upper():
            cypher += " LIMIT 100"

        return cypher

"""Prompts for Cypher query generation."""

ENTITY_EXTRACTION_PROMPT = """Extract named entities from the following question about movies/film.

Identify:
- Person names (actors, directors, writers, producers)
- Movie titles
- Genre names

Return a JSON object with these keys:
- "persons": list of person names
- "movies": list of movie titles
- "genres": list of genre names

Only include entities that are explicitly mentioned. Be precise with names.

Example:
Question: "What movies did Christopher Nolan direct with Christian Bale?"
Answer: {"persons": ["Christopher Nolan", "Christian Bale"], "movies": [], "genres": []}

Question: "List all action movies from the 1990s"
Answer: {"persons": [], "movies": [], "genres": ["Action"]}"""


CYPHER_GENERATION_PROMPT = """You are a Cypher query expert for a Neo4j movie database.

{schema}

Generate a Cypher query to answer the user's question. Follow these guidelines:

1. USE CASE-INSENSITIVE MATCHING for names and titles:
   - Use toLower() for string comparisons
   - Example: WHERE toLower(p.name) CONTAINS toLower('spielberg')

2. RELATIONSHIP PATTERNS:
   - For "worked with" queries: traverse through movies
   - For multi-hop: use variable-length paths or multiple MATCH clauses
   - For counting: use count() aggregate

3. COMMON QUERY PATTERNS:
   - Find person: MATCH (p:Person) WHERE toLower(p.name) CONTAINS toLower('name')
   - Find movie: MATCH (m:Movie) WHERE toLower(m.title) CONTAINS toLower('title')
   - Actor's movies: MATCH (p:Person)-[:ACTED_IN]->(m:Movie)
   - Director's movies: MATCH (p:Person)-[:DIRECTED]->(m:Movie)
   - Actors who worked together: MATCH (p1:Person)-[:ACTED_IN]->(m:Movie)<-[:ACTED_IN]-(p2:Person)
   - Actor-Director pairs: MATCH (a:Person)-[:ACTED_IN]->(m:Movie)<-[:DIRECTED]-(d:Person)

4. FOR MULTI-HOP QUERIES (e.g., "actors who worked with both X and Y"):
   MATCH (p1:Person {{name: 'X'}})-[:DIRECTED]->(m1:Movie)<-[:ACTED_IN]-(actor:Person)
   MATCH (p2:Person {{name: 'Y'}})-[:DIRECTED]->(m2:Movie)<-[:ACTED_IN]-(actor)
   RETURN DISTINCT actor.name

5. FOR AGGREGATIONS:
   - Count: RETURN count(m) as movie_count
   - Group by: RETURN p.name, count(m) ORDER BY count(m) DESC
   - Filter by decade: WHERE m.year >= 1990 AND m.year < 2000

6. FOR PATH QUERIES:
   - Shortest path: MATCH path = shortestPath((a:Person)-[*]-(b:Person))

7. ALWAYS:
   - Add LIMIT to prevent huge results (default LIMIT 100)
   - Return meaningful columns with aliases
   - Order results when appropriate

User Query: {user_query}
Extracted Entities: {entities}

Generate ONLY the Cypher query, no explanation. The query should directly answer the user's question."""

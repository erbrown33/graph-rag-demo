"""Graph exploration endpoints."""

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_graph_service
from app.db.neo4j import GraphService

router = APIRouter(tags=["graph"])


@router.get("/graph/schema")
async def get_graph_schema(
    graph: GraphService = Depends(get_graph_service),
):
    """Get the graph database schema."""
    return await graph.get_schema()


@router.get("/graph/explore")
async def explore_graph(
    entity_name: str = Query(..., description="Name of entity to explore"),
    entity_type: str = Query("Person", description="Type of entity (Person, Movie, Genre)"),
    depth: int = Query(1, ge=1, le=3, description="Depth of exploration"),
    graph: GraphService = Depends(get_graph_service),
):
    """Explore the graph neighborhood of an entity."""
    return await graph.explore_neighborhood(entity_name, entity_type, depth)


@router.get("/graph/stats")
async def get_graph_stats(
    graph: GraphService = Depends(get_graph_service),
):
    """Get statistics about the graph database."""
    return await graph.get_stats()

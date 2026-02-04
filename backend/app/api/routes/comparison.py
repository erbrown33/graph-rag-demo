"""Comparison endpoints for side-by-side RAG evaluation."""

from typing import AsyncGenerator

from fastapi import APIRouter, Depends, Query
from sse_starlette.sse import EventSourceResponse

from app.api.deps import get_comparison_service
from app.models.schemas import QueryRequest, ComparisonResult
from app.services.comparison import ComparisonService

router = APIRouter(tags=["comparison"])


# Predefined demo queries that showcase Graph RAG advantages
DEMO_QUERIES = [
    {
        "id": "multi_hop_1",
        "query": "Which actors have worked with both Christopher Nolan and Quentin Tarantino?",
        "category": "multi_hop",
        "description": "Tests multi-hop relationship traversal",
        "expected_advantage": "graph",
    },
    {
        "id": "multi_hop_2",
        "query": "What movies did Christopher Nolan direct that starred both Christian Bale and Michael Caine?",
        "category": "multi_hop",
        "description": "Tests intersection of multiple relationships",
        "expected_advantage": "graph",
    },
    {
        "id": "aggregation_1",
        "query": "How many movies did Morgan Freeman appear in during the 1990s?",
        "category": "aggregation",
        "description": "Tests counting with filters",
        "expected_advantage": "graph",
    },
    {
        "id": "aggregation_2",
        "query": "Which director has worked with Tom Hanks the most times?",
        "category": "aggregation",
        "description": "Tests aggregation with grouping",
        "expected_advantage": "graph",
    },
    {
        "id": "path_1",
        "query": "How are Kevin Bacon and Tom Hanks connected through movies?",
        "category": "path",
        "description": "Tests path finding between entities",
        "expected_advantage": "graph",
    },
    {
        "id": "consistency_1",
        "query": "List all Quentin Tarantino films in chronological order with their main cast members.",
        "category": "consistency",
        "description": "Tests complete enumeration with ordering",
        "expected_advantage": "graph",
    },
    {
        "id": "simple_1",
        "query": "Who directed The Shawshank Redemption?",
        "category": "simple",
        "description": "Simple factual query - both should work",
        "expected_advantage": "both",
    },
    {
        "id": "simple_2",
        "query": "What year was Pulp Fiction released?",
        "category": "simple",
        "description": "Simple factual query - both should work",
        "expected_advantage": "both",
    },
]


@router.post("/compare", response_model=ComparisonResult)
async def compare_rag(
    request: QueryRequest,
    comparison: ComparisonService = Depends(get_comparison_service),
) -> ComparisonResult:
    """Run side-by-side comparison of Vector and Graph RAG."""
    return await comparison.compare(request.query)


@router.get("/compare/stream")
async def stream_comparison(
    query: str = Query(..., description="The query to compare"),
    comparison: ComparisonService = Depends(get_comparison_service),
):
    """Stream side-by-side comparison via Server-Sent Events."""

    async def event_generator() -> AsyncGenerator[dict, None]:
        async for event in comparison.stream_compare(query):
            yield event

    return EventSourceResponse(event_generator())


@router.get("/demo/queries")
async def get_demo_queries():
    """Get predefined demo queries that showcase Graph RAG advantages."""
    return {
        "queries": DEMO_QUERIES,
        "categories": {
            "multi_hop": "Multi-hop relationship queries",
            "aggregation": "Counting and aggregation queries",
            "path": "Path finding and connection queries",
            "consistency": "Enumeration and ordering queries",
            "simple": "Simple factual queries (baseline)",
        },
    }

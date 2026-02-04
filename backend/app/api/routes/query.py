"""Query endpoints for Vector and Graph RAG."""

import json
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

from app.api.deps import get_vector_rag_service, get_graph_rag_service
from app.models.schemas import QueryRequest, RAGResponse, GraphRAGResponse
from app.services.vector_rag import VectorRAGService
from app.services.graph_rag import GraphRAGService

router = APIRouter(tags=["query"])


@router.post("/query/vector", response_model=RAGResponse)
async def vector_rag_query(
    request: QueryRequest,
    vector_rag: VectorRAGService = Depends(get_vector_rag_service),
) -> RAGResponse:
    """Execute a Vector RAG query."""
    return await vector_rag.query(request.query, request.top_k)


@router.post("/query/graph", response_model=GraphRAGResponse)
async def graph_rag_query(
    request: QueryRequest,
    graph_rag: GraphRAGService = Depends(get_graph_rag_service),
) -> GraphRAGResponse:
    """Execute a Graph RAG query."""
    return await graph_rag.query(request.query)


@router.get("/query/stream/vector")
async def stream_vector_rag(
    query: str = Query(..., description="The query to process"),
    top_k: int = Query(10, description="Number of chunks to retrieve"),
    vector_rag: VectorRAGService = Depends(get_vector_rag_service),
):
    """Stream Vector RAG response via Server-Sent Events."""

    async def event_generator() -> AsyncGenerator[dict, None]:
        async for event in vector_rag.stream_query(query, top_k):
            yield event

    return EventSourceResponse(event_generator())


@router.get("/query/stream/graph")
async def stream_graph_rag(
    query: str = Query(..., description="The query to process"),
    graph_rag: GraphRAGService = Depends(get_graph_rag_service),
):
    """Stream Graph RAG response via Server-Sent Events."""

    async def event_generator() -> AsyncGenerator[dict, None]:
        async for event in graph_rag.stream_query(query):
            yield event

    return EventSourceResponse(event_generator())

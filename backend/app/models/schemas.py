"""Pydantic models for API request/response schemas."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Request model for RAG queries."""

    query: str = Field(..., description="The natural language query")
    top_k: int = Field(10, ge=1, le=50, description="Number of results to retrieve")


class RetrievedChunk(BaseModel):
    """A chunk retrieved from vector search."""

    id: str
    text: str
    score: float
    metadata: dict[str, Any]


class RAGResponse(BaseModel):
    """Response model for Vector RAG queries."""

    query: str
    answer: str
    retrieved_chunks: list[RetrievedChunk]
    retrieval_method: str = "vector"
    latency_ms: float


class GraphNode(BaseModel):
    """A node from the graph database."""

    id: str
    labels: list[str]
    properties: dict[str, Any]


class GraphRelationship(BaseModel):
    """A relationship from the graph database."""

    id: str
    type: str
    start_node: str
    end_node: str
    properties: dict[str, Any] = {}


class GraphData(BaseModel):
    """Graph data returned from a query."""

    nodes: list[GraphNode]
    relationships: list[GraphRelationship]


class GraphRAGResponse(BaseModel):
    """Response model for Graph RAG queries."""

    query: str
    answer: str
    cypher_query: str
    graph_data: GraphData
    traversed_paths: list[list[str]] = []
    retrieval_method: str = "graph"
    latency_ms: float


class EvaluationMetrics(BaseModel):
    """Evaluation metrics for a RAG response."""

    factual_accuracy: float = Field(ge=0, le=10)
    groundedness: float = Field(ge=0, le=10)
    completeness: float = Field(ge=0, le=10)
    consistency: float = Field(ge=0, le=10)
    overall_score: float = Field(ge=0, le=10)


class EvaluationResult(BaseModel):
    """Result of evaluating a RAG response."""

    metrics: EvaluationMetrics
    hallucinated_claims: list[str] = []
    missing_information: list[str] = []
    reasoning: str


class EvaluationRequest(BaseModel):
    """Request model for evaluation endpoint."""

    query: str
    response: str
    context: str
    ground_truth: Optional[str] = None


class ComparisonResult(BaseModel):
    """Result of comparing Vector RAG vs Graph RAG."""

    query: str
    vector_response: RAGResponse
    graph_response: GraphRAGResponse
    vector_evaluation: EvaluationResult
    graph_evaluation: EvaluationResult
    winner: str  # "vector", "graph", or "tie"
    advantage_explanation: str
    timestamp: datetime = Field(default_factory=datetime.now)


class StreamEvent(BaseModel):
    """Event for SSE streaming."""

    event: str  # "token", "chunk", "graph", "complete", "error"
    data: dict[str, Any]

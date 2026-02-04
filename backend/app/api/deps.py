"""Dependency injection for FastAPI routes."""

from functools import lru_cache

from app.config import get_settings
from app.core.llm import get_llm
from app.core.embeddings import get_embeddings
from app.db.neo4j import neo4j_driver, GraphService
from app.db.chroma import chroma_client
from app.services.vector_rag import VectorRAGService
from app.services.graph_rag import GraphRAGService
from app.services.comparison import ComparisonService
from app.services.evaluation import EvaluationService
from app.services.cypher_generator import CypherGeneratorService

settings = get_settings()


@lru_cache
def get_graph_service() -> GraphService:
    """Get graph service instance."""
    return GraphService(neo4j_driver)


@lru_cache
def get_cypher_generator() -> CypherGeneratorService:
    """Get Cypher generator service instance."""
    return CypherGeneratorService(get_llm())


def get_vector_rag_service() -> VectorRAGService:
    """Get Vector RAG service instance."""
    return VectorRAGService(
        chroma_client=chroma_client,
        embeddings=get_embeddings(),
        llm=get_llm(),
        collection_name=settings.chroma_collection_movies,
    )


def get_graph_rag_service() -> GraphRAGService:
    """Get Graph RAG service instance."""
    return GraphRAGService(
        driver=neo4j_driver,
        llm=get_llm(),
        cypher_generator=get_cypher_generator(),
    )


def get_comparison_service() -> ComparisonService:
    """Get comparison service instance."""
    return ComparisonService(
        vector_rag=get_vector_rag_service(),
        graph_rag=get_graph_rag_service(),
        evaluation=get_evaluation_service(),
    )


def get_evaluation_service() -> EvaluationService:
    """Get evaluation service instance."""
    return EvaluationService(llm=get_llm())

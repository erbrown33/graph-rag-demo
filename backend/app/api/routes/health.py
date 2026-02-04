"""Health check endpoints."""

from fastapi import APIRouter

from app.db.neo4j import neo4j_driver
from app.db.chroma import chroma_client

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """Basic health check."""
    return {"status": "healthy"}


@router.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check including dependencies."""
    health_status = {
        "status": "healthy",
        "services": {
            "api": "healthy",
            "neo4j": "unknown",
            "chroma": "unknown",
        },
    }

    # Check Neo4j
    try:
        with neo4j_driver.session() as session:
            session.run("RETURN 1")
        health_status["services"]["neo4j"] = "healthy"
    except Exception as e:
        health_status["services"]["neo4j"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"

    # Check ChromaDB
    try:
        chroma_client.heartbeat()
        health_status["services"]["chroma"] = "healthy"
    except Exception as e:
        health_status["services"]["chroma"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"

    return health_status

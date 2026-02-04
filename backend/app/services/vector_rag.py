"""Vector RAG service implementation."""

import json
import time
from typing import Any, AsyncGenerator

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import OpenAIEmbeddings
from langchain_anthropic import ChatAnthropic

from app.models.schemas import RAGResponse, RetrievedChunk
from app.prompts.vector_rag import VECTOR_RAG_SYSTEM_PROMPT


class VectorRAGService:
    """Vector-based RAG implementation using ChromaDB."""

    def __init__(
        self,
        chroma_client,
        embeddings: OpenAIEmbeddings,
        llm: ChatAnthropic,
        collection_name: str,
    ):
        self.chroma_client = chroma_client
        self.embeddings = embeddings
        self.llm = llm
        self.collection_name = collection_name
        self._collection = None

    @property
    def collection(self):
        """Lazy-load the collection."""
        if self._collection is None:
            self._collection = self.chroma_client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    async def query(self, user_query: str, top_k: int = 10) -> RAGResponse:
        """Execute a Vector RAG query."""
        start_time = time.time()

        # 1. Embed the query
        query_embedding = self.embeddings.embed_query(user_query)

        # 2. Retrieve similar documents
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        # 3. Format retrieved chunks
        chunks = self._format_chunks(results)

        # 4. Format context for LLM
        context = self._format_context(chunks)

        # 5. Generate response
        answer = await self._generate_response(user_query, context)

        latency_ms = (time.time() - start_time) * 1000

        return RAGResponse(
            query=user_query,
            answer=answer,
            retrieved_chunks=chunks,
            retrieval_method="vector",
            latency_ms=latency_ms,
        )

    async def stream_query(
        self, user_query: str, top_k: int = 10
    ) -> AsyncGenerator[dict, None]:
        """Stream a Vector RAG query response."""
        start_time = time.time()

        # 1. Embed the query
        query_embedding = self.embeddings.embed_query(user_query)

        # 2. Retrieve similar documents
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        # 3. Format retrieved chunks
        chunks = self._format_chunks(results)

        # Send chunks event
        yield {
            "event": "chunks",
            "data": json.dumps({
                "chunks": [chunk.model_dump() for chunk in chunks]
            }),
        }

        # 4. Format context for LLM
        context = self._format_context(chunks)

        # 5. Stream response
        messages = [
            SystemMessage(content=VECTOR_RAG_SYSTEM_PROMPT),
            HumanMessage(content=f"Context:\n{context}\n\nQuestion: {user_query}"),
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

    def _format_chunks(self, results: dict) -> list[RetrievedChunk]:
        """Format ChromaDB results into RetrievedChunk objects."""
        chunks = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                chunks.append(
                    RetrievedChunk(
                        id=results["ids"][0][i] if results["ids"] else str(i),
                        text=doc,
                        score=1 - results["distances"][0][i] if results["distances"] else 0.0,
                        metadata=results["metadatas"][0][i] if results["metadatas"] else {},
                    )
                )
        return chunks

    def _format_context(self, chunks: list[RetrievedChunk]) -> str:
        """Format chunks into context string for LLM."""
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            metadata_str = ", ".join(
                f"{k}: {v}" for k, v in chunk.metadata.items() if v
            )
            context_parts.append(
                f"[{i}] {chunk.text}\n    Metadata: {metadata_str}"
            )
        return "\n\n".join(context_parts)

    async def _generate_response(self, query: str, context: str) -> str:
        """Generate LLM response with context."""
        messages = [
            SystemMessage(content=VECTOR_RAG_SYSTEM_PROMPT),
            HumanMessage(content=f"Context:\n{context}\n\nQuestion: {query}"),
        ]

        response = await self.llm.ainvoke(messages)
        return response.content

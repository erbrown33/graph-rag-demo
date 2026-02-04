"""Comparison service for side-by-side RAG evaluation."""

import asyncio
import json
from datetime import datetime
from typing import AsyncGenerator

from app.models.schemas import ComparisonResult, RAGResponse, GraphRAGResponse
from app.services.vector_rag import VectorRAGService
from app.services.graph_rag import GraphRAGService
from app.services.evaluation import EvaluationService

# Timeout for individual stream operations (in seconds)
STREAM_TIMEOUT = 120  # 2 minutes total timeout per stream
KEEPALIVE_INTERVAL = 15  # Send keepalive every 15 seconds


class ComparisonService:
    """Service for running side-by-side comparisons of Vector vs Graph RAG."""

    def __init__(
        self,
        vector_rag: VectorRAGService,
        graph_rag: GraphRAGService,
        evaluation: EvaluationService,
    ):
        self.vector_rag = vector_rag
        self.graph_rag = graph_rag
        self.evaluation = evaluation

    async def compare(self, query: str) -> ComparisonResult:
        """Run a side-by-side comparison of Vector and Graph RAG."""
        # Run both RAG approaches in parallel
        vector_task = asyncio.create_task(self.vector_rag.query(query))
        graph_task = asyncio.create_task(self.graph_rag.query(query))

        vector_response, graph_response = await asyncio.gather(
            vector_task, graph_task
        )

        # Evaluate both responses in parallel
        vector_context = "\n".join(
            chunk.text for chunk in vector_response.retrieved_chunks
        )
        graph_context = self._format_graph_context(graph_response)

        vector_eval_task = asyncio.create_task(
            self.evaluation.evaluate_response(
                query=query,
                response=vector_response.answer,
                context=vector_context,
            )
        )
        graph_eval_task = asyncio.create_task(
            self.evaluation.evaluate_response(
                query=query,
                response=graph_response.answer,
                context=graph_context,
            )
        )

        vector_evaluation, graph_evaluation = await asyncio.gather(
            vector_eval_task, graph_eval_task
        )

        # Determine winner
        winner, explanation = self._determine_winner(
            vector_evaluation, graph_evaluation, query
        )

        return ComparisonResult(
            query=query,
            vector_response=vector_response,
            graph_response=graph_response,
            vector_evaluation=vector_evaluation,
            graph_evaluation=graph_evaluation,
            winner=winner,
            advantage_explanation=explanation,
            timestamp=datetime.now(),
        )

    async def stream_compare(self, query: str) -> AsyncGenerator[dict, None]:
        """Stream a side-by-side comparison with true interleaving."""
        # Shared state for collecting tokens and data
        vector_tokens = []
        graph_tokens = []
        vector_chunks = None
        graph_data = None

        # Queue for true interleaving - events are yielded as they arrive
        event_queue: asyncio.Queue = asyncio.Queue()

        # Track completion and errors
        streams_done = {"vector": False, "graph": False}
        stream_errors = {"vector": None, "graph": None}

        async def consume_stream(gen, source_type: str):
            """Consume a stream and push events to the queue immediately."""
            nonlocal vector_chunks, graph_data
            try:
                async for event in gen:
                    event_name = event.get("event", "unknown")

                    # Track data for evaluation
                    if source_type == "vector":
                        if event_name == "chunks":
                            data = json.loads(event["data"])
                            vector_chunks = data["chunks"]
                        elif event_name == "token":
                            data = json.loads(event["data"])
                            vector_tokens.append(data["content"])
                    else:  # graph
                        if event_name == "graph":
                            data = json.loads(event["data"])
                            graph_data = data
                        elif event_name == "token":
                            data = json.loads(event["data"])
                            graph_tokens.append(data["content"])

                    # Push event to queue immediately for true interleaving
                    await event_queue.put({
                        "type": source_type,
                        "event": event,
                        "done": False,
                    })

            except asyncio.TimeoutError:
                stream_errors[source_type] = "timeout"
                await event_queue.put({
                    "type": source_type,
                    "event": {
                        "event": "error",
                        "data": json.dumps({"error": f"{source_type} stream timed out"}),
                    },
                    "done": False,
                })
            except Exception as e:
                stream_errors[source_type] = str(e)
                await event_queue.put({
                    "type": source_type,
                    "event": {
                        "event": "error",
                        "data": json.dumps({"error": f"{source_type} error: {str(e)}"}),
                    },
                    "done": False,
                })
            finally:
                streams_done[source_type] = True
                await event_queue.put({
                    "type": source_type,
                    "event": None,
                    "done": True,
                })

        async def keepalive_sender():
            """Send periodic keepalive events to prevent browser timeout."""
            try:
                while not all(streams_done.values()):
                    await asyncio.sleep(KEEPALIVE_INTERVAL)
                    if not all(streams_done.values()):
                        await event_queue.put({
                            "type": "system",
                            "event": {
                                "event": "keepalive",
                                "data": json.dumps({"timestamp": datetime.now().isoformat()}),
                            },
                            "done": False,
                        })
            except asyncio.CancelledError:
                pass

        # Start stream consumers with timeout
        vector_gen = self.vector_rag.stream_query(query)
        graph_gen = self.graph_rag.stream_query(query)

        vector_task = asyncio.create_task(
            asyncio.wait_for(consume_stream(vector_gen, "vector"), timeout=STREAM_TIMEOUT)
        )
        graph_task = asyncio.create_task(
            asyncio.wait_for(consume_stream(graph_gen, "graph"), timeout=STREAM_TIMEOUT)
        )
        keepalive_task = asyncio.create_task(keepalive_sender())

        # Yield events as they arrive (true interleaving)
        done_count = 0
        try:
            while done_count < 2:
                try:
                    # Use timeout on queue get to avoid hanging forever
                    item = await asyncio.wait_for(event_queue.get(), timeout=STREAM_TIMEOUT)

                    if item["done"]:
                        done_count += 1
                        continue

                    # Yield the event immediately
                    source_type = item["type"]
                    event = item["event"]

                    if source_type == "system":
                        # Keepalive events use their own event name
                        yield {
                            "event": event["event"],
                            "data": event["data"],
                        }
                    else:
                        yield {
                            "event": f"{source_type}_{event['event']}",
                            "data": event["data"],
                        }

                except asyncio.TimeoutError:
                    # Queue get timed out - something is stuck
                    yield {
                        "event": "error",
                        "data": json.dumps({"error": "Stream processing timed out"}),
                    }
                    break

        finally:
            # Clean up tasks
            keepalive_task.cancel()
            try:
                await keepalive_task
            except asyncio.CancelledError:
                pass

            # Ensure stream tasks complete or are cancelled
            for task in [vector_task, graph_task]:
                if not task.done():
                    task.cancel()
                    try:
                        await task
                    except (asyncio.CancelledError, asyncio.TimeoutError):
                        pass

        # After both complete (or error), send evaluation
        vector_answer = "".join(vector_tokens)
        graph_answer = "".join(graph_tokens)

        # Build context for evaluation
        if vector_chunks:
            vector_context = "\n".join(c.get("text", "") for c in vector_chunks)
        else:
            vector_context = ""

        if graph_data:
            # Use the formatted context if available, otherwise fall back to raw data
            graph_context = graph_data.get("context", "") or json.dumps(graph_data, indent=2)
        else:
            graph_context = ""

        # Only evaluate if we have responses
        if vector_answer or graph_answer:
            try:
                # Run evaluations in parallel with timeout
                vector_eval_task = asyncio.create_task(
                    self.evaluation.evaluate_response(
                        query=query, response=vector_answer, context=vector_context
                    )
                )
                graph_eval_task = asyncio.create_task(
                    self.evaluation.evaluate_response(
                        query=query, response=graph_answer, context=graph_context
                    )
                )

                vector_eval, graph_eval = await asyncio.wait_for(
                    asyncio.gather(vector_eval_task, graph_eval_task),
                    timeout=60  # 60 second timeout for evaluation
                )

                winner, explanation = self._determine_winner(vector_eval, graph_eval, query)

                # Add error notes to explanation if streams had issues
                if stream_errors["vector"]:
                    explanation += f" Note: Vector stream had an error ({stream_errors['vector']})."
                if stream_errors["graph"]:
                    explanation += f" Note: Graph stream had an error ({stream_errors['graph']})."

                yield {
                    "event": "evaluation",
                    "data": json.dumps({
                        "vector_evaluation": vector_eval.model_dump(),
                        "graph_evaluation": graph_eval.model_dump(),
                        "winner": winner,
                        "explanation": explanation,
                    }),
                }
            except asyncio.TimeoutError:
                yield {
                    "event": "error",
                    "data": json.dumps({"error": "Evaluation timed out"}),
                }
            except Exception as e:
                yield {
                    "event": "error",
                    "data": json.dumps({"error": f"Evaluation failed: {str(e)}"}),
                }
        else:
            yield {
                "event": "error",
                "data": json.dumps({"error": "No responses generated from either RAG approach"}),
            }

    def _format_graph_context(self, response: GraphRAGResponse) -> str:
        """Format graph response as context string."""
        parts = [f"Cypher Query: {response.cypher_query}"]

        if response.graph_data.nodes:
            parts.append(f"Nodes: {len(response.graph_data.nodes)}")
            for node in response.graph_data.nodes[:10]:
                name = node.properties.get("name") or node.properties.get("title")
                parts.append(f"  - {node.labels[0]}: {name}")

        if response.traversed_paths:
            parts.append("Paths:")
            for path in response.traversed_paths[:5]:
                parts.append(f"  - {' '.join(path)}")

        return "\n".join(parts)

    def _determine_winner(
        self, vector_eval, graph_eval, query: str
    ) -> tuple[str, str]:
        """Determine which RAG approach performed better."""
        vector_score = vector_eval.metrics.overall_score
        graph_score = graph_eval.metrics.overall_score

        # Check for significant difference (>1 point)
        diff = graph_score - vector_score

        if abs(diff) < 0.5:
            return "tie", "Both approaches performed similarly for this query."

        if diff > 0:
            winner = "graph"
            reasons = []

            # Analyze why graph won
            if graph_eval.metrics.factual_accuracy > vector_eval.metrics.factual_accuracy:
                reasons.append("higher factual accuracy")
            if graph_eval.metrics.completeness > vector_eval.metrics.completeness:
                reasons.append("more complete answer")
            if len(vector_eval.hallucinated_claims) > len(graph_eval.hallucinated_claims):
                reasons.append("fewer hallucinations")

            explanation = f"Graph RAG performed better ({graph_score:.1f} vs {vector_score:.1f})"
            if reasons:
                explanation += f" with {', '.join(reasons)}"

            # Add query-specific explanation
            query_lower = query.lower()
            if any(word in query_lower for word in ["both", "and", "between", "connection"]):
                explanation += ". Multi-hop relationship queries benefit from graph traversal."
            elif any(word in query_lower for word in ["how many", "count", "most"]):
                explanation += ". Aggregation queries are more precise with graph queries."
            elif any(word in query_lower for word in ["list", "all", "chronological"]):
                explanation += ". Complete enumeration is reliable with graph traversal."

        else:
            winner = "vector"
            reasons = []

            if vector_eval.metrics.factual_accuracy > graph_eval.metrics.factual_accuracy:
                reasons.append("higher factual accuracy")
            if vector_eval.metrics.completeness > graph_eval.metrics.completeness:
                reasons.append("more complete answer")

            explanation = f"Vector RAG performed better ({vector_score:.1f} vs {graph_score:.1f})"
            if reasons:
                explanation += f" with {', '.join(reasons)}"
            explanation += ". Simple factual queries can work well with semantic search."

        return winner, explanation

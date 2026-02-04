"""Evaluation service for RAG response quality assessment."""

import json
import re
from typing import Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_anthropic import ChatAnthropic

from app.models.schemas import EvaluationResult, EvaluationMetrics
from app.prompts.evaluation import EVALUATION_PROMPT


class EvaluationService:
    """Service for evaluating RAG responses for accuracy and hallucinations."""

    def __init__(self, llm: ChatAnthropic):
        self.llm = llm

    async def evaluate_response(
        self,
        query: str,
        response: str,
        context: str,
        ground_truth: Optional[str] = None,
    ) -> EvaluationResult:
        """Evaluate a RAG response using LLM-as-judge."""
        prompt = EVALUATION_PROMPT.format(
            query=query,
            response=response,
            context=context[:4000],  # Truncate context to avoid token limits
            ground_truth=ground_truth or "Not provided",
        )

        messages = [
            SystemMessage(content="You are an expert evaluator assessing AI response quality."),
            HumanMessage(content=prompt),
        ]

        llm_response = await self.llm.ainvoke(messages)
        content = llm_response.content

        # Parse the evaluation response
        return self._parse_evaluation(content)

    def _parse_evaluation(self, content: str) -> EvaluationResult:
        """Parse LLM evaluation response into structured result."""
        # Try to extract JSON from response
        json_match = re.search(r'\{[^{}]*\}', content, re.DOTALL)

        if json_match:
            try:
                data = json.loads(json_match.group())

                metrics = EvaluationMetrics(
                    factual_accuracy=float(data.get("factual_accuracy", 5)),
                    groundedness=float(data.get("groundedness", 5)),
                    completeness=float(data.get("completeness", 5)),
                    consistency=float(data.get("consistency", 5)),
                    overall_score=self._calculate_overall(
                        float(data.get("factual_accuracy", 5)),
                        float(data.get("groundedness", 5)),
                        float(data.get("completeness", 5)),
                        float(data.get("consistency", 5)),
                    ),
                )

                return EvaluationResult(
                    metrics=metrics,
                    hallucinated_claims=data.get("hallucinated_claims", []),
                    missing_information=data.get("missing_information", []),
                    reasoning=data.get("reasoning", ""),
                )
            except (json.JSONDecodeError, KeyError, ValueError):
                pass

        # Fallback: extract scores from text
        return self._parse_text_evaluation(content)

    def _parse_text_evaluation(self, content: str) -> EvaluationResult:
        """Parse evaluation from free-form text."""
        # Try to find numeric scores
        scores = {
            "factual_accuracy": 5.0,
            "groundedness": 5.0,
            "completeness": 5.0,
            "consistency": 5.0,
        }

        # Look for patterns like "Factual Accuracy: 8/10" or "factual_accuracy: 8"
        for metric in scores.keys():
            pattern = rf'{metric.replace("_", "[ _]")}[:\s]+(\d+(?:\.\d+)?)'
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                scores[metric] = min(10.0, float(match.group(1)))

        # Look for hallucinated claims
        hallucinations = []
        hall_match = re.search(
            r'hallucinated[^:]*:\s*\[([^\]]*)\]', content, re.IGNORECASE
        )
        if hall_match:
            items = re.findall(r'"([^"]+)"', hall_match.group(1))
            hallucinations = items

        metrics = EvaluationMetrics(
            factual_accuracy=scores["factual_accuracy"],
            groundedness=scores["groundedness"],
            completeness=scores["completeness"],
            consistency=scores["consistency"],
            overall_score=self._calculate_overall(
                scores["factual_accuracy"],
                scores["groundedness"],
                scores["completeness"],
                scores["consistency"],
            ),
        )

        return EvaluationResult(
            metrics=metrics,
            hallucinated_claims=hallucinations,
            missing_information=[],
            reasoning=content[:500],  # Use first part of response as reasoning
        )

    def _calculate_overall(
        self,
        accuracy: float,
        groundedness: float,
        completeness: float,
        consistency: float,
    ) -> float:
        """Calculate overall score with weighted average.

        Weights:
        - Factual accuracy: 30% (correctness of stated facts)
        - Completeness: 35% (most important - did it answer the question?)
        - Groundedness: 25% (is the answer based on context?)
        - Consistency: 10%
        """
        return (
            accuracy * 0.30
            + completeness * 0.35
            + groundedness * 0.25
            + consistency * 0.10
        )

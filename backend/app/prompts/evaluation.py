"""Prompts for RAG response evaluation."""

EVALUATION_PROMPT = """Evaluate the following AI response for accuracy and quality in answering the user's question.

QUERY: {query}

RESPONSE: {response}

RETRIEVED CONTEXT: {context}

GROUND TRUTH (if available): {ground_truth}

Evaluate the response on these criteria (score each 0-10):

1. FACTUAL ACCURACY (0-10): Are the stated facts correct?
   - 10: All facts are correct (verifiable from context OR known to be true)
   - 5: Some facts correct, some incorrect
   - 0: Major factual errors
   NOTE: A correct answer is accurate even if the context is sparse. Judge the facts themselves, not just context coverage.

2. GROUNDEDNESS (0-10): Is the response appropriately based on the retrieved context?
   - 10: Response correctly uses available context to answer the question
   - 5: Response partially uses context or makes reasonable inferences
   - 0: Response ignores relevant context or fabricates information
   IMPORTANT: If the context contains information that could answer the question but the response says "I don't know" or refuses to answer, score groundedness LOW (0-3) because the response failed to use the available context.

3. COMPLETENESS (0-10): Does the response fully answer the question?
   - 10: Complete answer addressing all aspects of the question
   - 5: Partial answer, missing some details
   - 0: Does not answer the question at all (including "I don't know" responses)

4. CONSISTENCY (0-10): Is the response internally consistent and coherent?
   - 10: No contradictions, logical flow
   - 5: Minor inconsistencies
   - 0: Major contradictions

CRITICAL: The goal of RAG is to ANSWER questions using retrieved context. A response that correctly answers the question using context should score higher than a response that refuses to answer. "I don't know" is only appropriate when the context truly lacks the needed information.

For claims that are factually WRONG (not just unsupported), list them as hallucinations.

Output your evaluation as JSON:
{{
  "factual_accuracy": <score>,
  "groundedness": <score>,
  "completeness": <score>,
  "consistency": <score>,
  "hallucinated_claims": ["claim1", "claim2"],
  "missing_information": ["info1", "info2"],
  "reasoning": "Brief explanation of your evaluation"
}}"""

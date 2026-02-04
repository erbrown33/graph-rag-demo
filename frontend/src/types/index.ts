export interface RetrievedChunk {
  id: string;
  text: string;
  score: number;
  metadata: Record<string, unknown>;
}

export interface GraphNode {
  id: string;
  labels: string[];
  properties: Record<string, unknown>;
}

export interface GraphRelationship {
  id: string;
  type: string;
  start_node: string;
  end_node: string;
  properties: Record<string, unknown>;
}

export interface GraphData {
  nodes: GraphNode[];
  relationships: GraphRelationship[];
}

export interface EvaluationMetrics {
  factual_accuracy: number;
  groundedness: number;
  completeness: number;
  consistency: number;
  overall_score: number;
}

export interface EvaluationResult {
  metrics: EvaluationMetrics;
  hallucinated_claims: string[];
  missing_information: string[];
  reasoning: string;
}

export interface RAGResponse {
  query: string;
  answer: string;
  retrieved_chunks: RetrievedChunk[];
  retrieval_method: 'vector';
  latency_ms: number;
}

export interface GraphRAGResponse {
  query: string;
  answer: string;
  cypher_query: string;
  graph_data: GraphData;
  traversed_paths: string[][];
  retrieval_method: 'graph';
  latency_ms: number;
}

export interface ComparisonResult {
  query: string;
  vector_response: RAGResponse;
  graph_response: GraphRAGResponse;
  vector_evaluation: EvaluationResult;
  graph_evaluation: EvaluationResult;
  winner: 'vector' | 'graph' | 'tie';
  advantage_explanation: string;
  timestamp: string;
}

export interface DemoQuery {
  id: string;
  query: string;
  category: string;
  description: string;
  expected_advantage: 'vector' | 'graph' | 'both';
}

export interface StreamState {
  vectorResponse: string;
  graphResponse: string;
  vectorChunks: RetrievedChunk[];
  graphData: GraphData | null;
  cypherQuery: string;
  isStreaming: boolean;
  evaluation: {
    vector: EvaluationResult | null;
    graph: EvaluationResult | null;
    winner: string;
    explanation: string;
  } | null;
}

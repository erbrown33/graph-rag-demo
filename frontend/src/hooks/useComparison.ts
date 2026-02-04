import { useCallback, useRef } from 'react';
import { useStore } from '../store';
import { createComparisonStream, runComparison } from '../services/api';

export function useComparison() {
  const {
    addToHistory,
    updateStreamState,
    resetStreamState,
    setComparisonResult,
    setIsLoading,
    setError,
  } = useStore();

  const eventSourceRef = useRef<EventSource | null>(null);

  const startComparison = useCallback(
    async (query: string) => {
      // Clean up any existing stream
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }

      // Reset state
      resetStreamState();
      setComparisonResult(null);
      setError(null);
      setIsLoading(true);
      addToHistory(query);

      // Start streaming
      updateStreamState({ isStreaming: true });

      try {
        const eventSource = createComparisonStream(query);
        eventSourceRef.current = eventSource;

        eventSource.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            handleStreamEvent(event.type || 'message', data);
          } catch (err) {
            console.error('Failed to parse SSE data:', err);
          }
        };

        // Handle named events
        eventSource.addEventListener('vector_token', (event) => {
          const data = JSON.parse((event as MessageEvent).data);
          const currentState = useStore.getState().streamState;
          updateStreamState({
            vectorResponse: currentState.vectorResponse + data.content,
          });
        });

        eventSource.addEventListener('graph_token', (event) => {
          const data = JSON.parse((event as MessageEvent).data);
          const currentState = useStore.getState().streamState;
          updateStreamState({
            graphResponse: currentState.graphResponse + data.content,
          });
        });

        eventSource.addEventListener('vector_chunks', (event) => {
          const data = JSON.parse((event as MessageEvent).data);
          updateStreamState({ vectorChunks: data.chunks });
        });

        eventSource.addEventListener('graph_cypher', (event) => {
          const data = JSON.parse((event as MessageEvent).data);
          updateStreamState({ cypherQuery: data.cypher });
        });

        eventSource.addEventListener('graph_graph', (event) => {
          const data = JSON.parse((event as MessageEvent).data);
          updateStreamState({ graphData: data });
        });

        eventSource.addEventListener('evaluation', (event) => {
          const data = JSON.parse((event as MessageEvent).data);
          updateStreamState({
            evaluation: {
              vector: data.vector_evaluation,
              graph: data.graph_evaluation,
              winner: data.winner,
              explanation: data.explanation,
            },
            isStreaming: false,
          });
          setIsLoading(false);
          eventSource.close();
        });

        // Handle keepalive events (prevents browser timeout)
        eventSource.addEventListener('keepalive', () => {
          // Just acknowledge the keepalive, no state update needed
          console.debug('SSE keepalive received');
        });

        // Handle error events from the server
        eventSource.addEventListener('error', (event) => {
          try {
            const data = JSON.parse((event as MessageEvent).data);
            console.error('Server error:', data.error);
            setError(data.error);
          } catch {
            // If it's not a JSON error event, it's a connection error
            console.error('SSE connection error');
          }
        });

        // Handle vector/graph specific errors
        eventSource.addEventListener('vector_error', (event) => {
          const data = JSON.parse((event as MessageEvent).data);
          console.error('Vector RAG error:', data.error);
        });

        eventSource.addEventListener('graph_error', (event) => {
          const data = JSON.parse((event as MessageEvent).data);
          console.error('Graph RAG error:', data.error);
        });

        eventSource.onerror = (err) => {
          console.error('SSE Error:', err);
          // Fall back to non-streaming
          eventSource.close();
          fallbackToNonStreaming(query);
        };
      } catch (err) {
        console.error('Failed to start streaming:', err);
        fallbackToNonStreaming(query);
      }
    },
    [
      addToHistory,
      resetStreamState,
      setComparisonResult,
      setError,
      setIsLoading,
      updateStreamState,
    ]
  );

  const fallbackToNonStreaming = async (query: string) => {
    try {
      const result = await runComparison(query);
      setComparisonResult(result);
      updateStreamState({
        vectorResponse: result.vector_response.answer,
        graphResponse: result.graph_response.answer,
        vectorChunks: result.vector_response.retrieved_chunks,
        graphData: result.graph_response.graph_data,
        cypherQuery: result.graph_response.cypher_query,
        evaluation: {
          vector: result.vector_evaluation,
          graph: result.graph_evaluation,
          winner: result.winner,
          explanation: result.advantage_explanation,
        },
        isStreaming: false,
      });
    } catch (err) {
      setError(`Comparison failed: ${err instanceof Error ? err.message : 'Unknown error'}`);
    } finally {
      setIsLoading(false);
      updateStreamState({ isStreaming: false });
    }
  };

  const handleStreamEvent = (eventType: string, data: unknown) => {
    // Generic handler for unnamed events
    console.log('Stream event:', eventType, data);
  };

  const stopComparison = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    updateStreamState({ isStreaming: false });
    setIsLoading(false);
  }, [updateStreamState, setIsLoading]);

  return {
    startComparison,
    stopComparison,
  };
}

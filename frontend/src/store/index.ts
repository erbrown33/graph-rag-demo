import { create } from 'zustand';
import type { ComparisonResult, DemoQuery, StreamState } from '../types';

interface AppState {
  // Query state
  currentQuery: string;
  setCurrentQuery: (query: string) => void;

  // Demo queries
  demoQueries: DemoQuery[];
  setDemoQueries: (queries: DemoQuery[]) => void;

  // Comparison results
  comparisonResult: ComparisonResult | null;
  setComparisonResult: (result: ComparisonResult | null) => void;

  // Streaming state
  streamState: StreamState;
  updateStreamState: (updates: Partial<StreamState>) => void;
  resetStreamState: () => void;

  // Query history
  queryHistory: string[];
  addToHistory: (query: string) => void;

  // UI state
  isLoading: boolean;
  setIsLoading: (loading: boolean) => void;
  error: string | null;
  setError: (error: string | null) => void;
}

const initialStreamState: StreamState = {
  vectorResponse: '',
  graphResponse: '',
  vectorChunks: [],
  graphData: null,
  cypherQuery: '',
  isStreaming: false,
  evaluation: null,
};

export const useStore = create<AppState>((set) => ({
  // Query state
  currentQuery: '',
  setCurrentQuery: (query) => set({ currentQuery: query }),

  // Demo queries
  demoQueries: [],
  setDemoQueries: (queries) => set({ demoQueries: queries }),

  // Comparison results
  comparisonResult: null,
  setComparisonResult: (result) => set({ comparisonResult: result }),

  // Streaming state
  streamState: initialStreamState,
  updateStreamState: (updates) =>
    set((state) => ({
      streamState: { ...state.streamState, ...updates },
    })),
  resetStreamState: () => set({ streamState: initialStreamState }),

  // Query history
  queryHistory: [],
  addToHistory: (query) =>
    set((state) => ({
      queryHistory: [query, ...state.queryHistory.filter((q) => q !== query)].slice(0, 10),
    })),

  // UI state
  isLoading: false,
  setIsLoading: (loading) => set({ isLoading: loading }),
  error: null,
  setError: (error) => set({ error }),
}));

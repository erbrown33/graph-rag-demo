import { useEffect } from 'react';
import { useStore } from './store';
import { fetchDemoQueries } from './services/api';
import Header from './components/Layout/Header';
import QueryInput from './components/Query/QueryInput';
import SuggestedQueries from './components/Query/SuggestedQueries';
import ComparisonView from './components/Comparison/ComparisonView';

function App() {
  const { setDemoQueries, streamState, error, setError } = useStore();

  useEffect(() => {
    // Load demo queries on mount
    fetchDemoQueries()
      .then((data) => setDemoQueries(data.queries))
      .catch((err) => {
        console.error('Failed to load demo queries:', err);
        // Don't show error for this, just use fallback
      });
  }, [setDemoQueries]);

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />

      <main className="max-w-7xl mx-auto px-4 py-6">
        {/* Error banner */}
        {error && (
          <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            <div className="flex justify-between items-center">
              <span>{error}</span>
              <button
                onClick={() => setError(null)}
                className="text-red-500 hover:text-red-700"
              >
                ✕
              </button>
            </div>
          </div>
        )}

        {/* Query Input Section */}
        <section className="mb-6">
          <QueryInput />
        </section>

        {/* Suggested Queries */}
        <section className="mb-8">
          <SuggestedQueries />
        </section>

        {/* Comparison Results */}
        {(streamState.isStreaming ||
          streamState.vectorResponse ||
          streamState.graphResponse) && (
          <section>
            <ComparisonView />
          </section>
        )}

        {/* Empty State */}
        {!streamState.isStreaming &&
          !streamState.vectorResponse &&
          !streamState.graphResponse && (
            <section className="text-center py-16">
              <div className="max-w-md mx-auto">
                <div className="text-6xl mb-4">🎬</div>
                <h2 className="text-xl font-semibold text-slate-700 mb-2">
                  Compare Vector RAG vs Graph RAG
                </h2>
                <p className="text-slate-500">
                  Enter a question about movies, actors, or directors to see how
                  traditional vector search compares to graph-based retrieval.
                </p>
              </div>
            </section>
          )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 mt-12 py-6 text-center text-slate-500 text-sm">
        <p>Graph RAG Demo • IMDB Dataset • Built with Neo4j + ChromaDB + Claude</p>
      </footer>
    </div>
  );
}

export default App;

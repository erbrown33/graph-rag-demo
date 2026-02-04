import { useState, FormEvent } from 'react';
import { Search, Loader2 } from 'lucide-react';
import { useStore } from '../../store';
import { useComparison } from '../../hooks/useComparison';

export default function QueryInput() {
  const { currentQuery, setCurrentQuery, streamState } = useStore();
  const { startComparison } = useComparison();
  const [localQuery, setLocalQuery] = useState(currentQuery);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (localQuery.trim() && !streamState.isStreaming) {
      setCurrentQuery(localQuery.trim());
      startComparison(localQuery.trim());
    }
  };

  return (
    <form onSubmit={handleSubmit} className="relative">
      <div className="relative">
        <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
        <input
          type="text"
          value={localQuery}
          onChange={(e) => setLocalQuery(e.target.value)}
          placeholder="Ask about movies, actors, or directors..."
          className="w-full pl-12 pr-32 py-4 text-lg border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent shadow-sm"
          disabled={streamState.isStreaming}
        />
        <button
          type="submit"
          disabled={!localQuery.trim() || streamState.isStreaming}
          className="absolute right-2 top-1/2 -translate-y-1/2 px-6 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:bg-slate-300 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
        >
          {streamState.isStreaming ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Running...
            </>
          ) : (
            'Compare'
          )}
        </button>
      </div>
    </form>
  );
}

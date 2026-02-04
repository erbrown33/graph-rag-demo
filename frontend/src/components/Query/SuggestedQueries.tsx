import { useStore } from '../../store';
import { useComparison } from '../../hooks/useComparison';
import clsx from 'clsx';

// Fallback queries if API fails
const FALLBACK_QUERIES = [
  {
    id: 'multi_hop_1',
    query: 'Which actors have worked with both Christopher Nolan and Quentin Tarantino?',
    category: 'multi_hop',
    description: 'Multi-hop relationship traversal',
    expected_advantage: 'graph' as const,
  },
  {
    id: 'aggregation_1',
    query: 'How many movies did Morgan Freeman appear in during the 1990s?',
    category: 'aggregation',
    description: 'Counting with filters',
    expected_advantage: 'graph' as const,
  },
  {
    id: 'path_1',
    query: 'How are Kevin Bacon and Tom Hanks connected through movies?',
    category: 'path',
    description: 'Path finding',
    expected_advantage: 'graph' as const,
  },
  {
    id: 'simple_1',
    query: 'Who directed The Shawshank Redemption?',
    category: 'simple',
    description: 'Simple factual query',
    expected_advantage: 'both' as const,
  },
];

const CATEGORY_COLORS: Record<string, string> = {
  multi_hop: 'bg-purple-100 text-purple-700 border-purple-200',
  aggregation: 'bg-green-100 text-green-700 border-green-200',
  path: 'bg-yellow-100 text-yellow-700 border-yellow-200',
  consistency: 'bg-pink-100 text-pink-700 border-pink-200',
  simple: 'bg-slate-100 text-slate-700 border-slate-200',
};

export default function SuggestedQueries() {
  const { demoQueries, setCurrentQuery, streamState } = useStore();
  const { startComparison } = useComparison();

  const queries = demoQueries.length > 0 ? demoQueries : FALLBACK_QUERIES;

  const handleQueryClick = (query: string) => {
    if (!streamState.isStreaming) {
      setCurrentQuery(query);
      startComparison(query);
    }
  };

  return (
    <div>
      <h3 className="text-sm font-medium text-slate-500 mb-3">
        Try these example queries:
      </h3>
      <div className="flex flex-wrap gap-2">
        {queries.map((q) => (
          <button
            key={q.id}
            onClick={() => handleQueryClick(q.query)}
            disabled={streamState.isStreaming}
            className={clsx(
              'px-3 py-2 text-sm rounded-lg border transition-all',
              'hover:shadow-md disabled:opacity-50 disabled:cursor-not-allowed',
              CATEGORY_COLORS[q.category] || CATEGORY_COLORS.simple
            )}
            title={q.description}
          >
            <span className="mr-2">
              {q.expected_advantage === 'graph' ? '📊' : '📝'}
            </span>
            {q.query.length > 60 ? q.query.slice(0, 60) + '...' : q.query}
          </button>
        ))}
      </div>
      <p className="text-xs text-slate-400 mt-2">
        📊 = Graph RAG expected to perform better • 📝 = Both should work well
      </p>
    </div>
  );
}

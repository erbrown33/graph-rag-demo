import { useStore } from '../../store';
import ResponseCard from './ResponseCard';
import MetricsPanel from './MetricsPanel';
import ChunkViewer from '../Visualization/ChunkViewer';
import GraphViewer from '../Visualization/GraphViewer';
import { Trophy, Equal } from 'lucide-react';
import clsx from 'clsx';

export default function ComparisonView() {
  const { streamState, currentQuery } = useStore();
  const { vectorResponse, graphResponse, evaluation, isStreaming } = streamState;

  return (
    <div className="space-y-6">
      {/* Query Display */}
      <div className="bg-white rounded-lg border border-slate-200 p-4">
        <h2 className="text-sm font-medium text-slate-500 mb-1">Query</h2>
        <p className="text-lg text-slate-800">{currentQuery}</p>
      </div>

      {/* Winner Banner */}
      {evaluation && !isStreaming && (
        <div
          className={clsx(
            'rounded-lg p-4 flex items-center gap-3',
            evaluation.winner === 'graph'
              ? 'bg-blue-50 border border-blue-200'
              : evaluation.winner === 'vector'
              ? 'bg-orange-50 border border-orange-200'
              : 'bg-slate-50 border border-slate-200'
          )}
        >
          {evaluation.winner === 'tie' ? (
            <Equal className="w-6 h-6 text-slate-500" />
          ) : (
            <Trophy
              className={clsx(
                'w-6 h-6',
                evaluation.winner === 'graph' ? 'text-blue-600' : 'text-orange-600'
              )}
            />
          )}
          <div>
            <span className="font-semibold">
              {evaluation.winner === 'tie'
                ? 'Tie!'
                : `${evaluation.winner === 'graph' ? 'Graph' : 'Vector'} RAG Wins`}
            </span>
            <p className="text-sm text-slate-600">{evaluation.explanation}</p>
          </div>
        </div>
      )}

      {/* Side-by-Side Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Vector RAG Side */}
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-orange-500"></span>
            <h3 className="text-lg font-semibold text-orange-700">Vector RAG</h3>
            {evaluation && (
              <span className="ml-auto text-sm font-medium text-orange-600">
                Score: {evaluation.vector?.metrics.overall_score.toFixed(1)}/10
              </span>
            )}
          </div>

          <ResponseCard
            response={vectorResponse}
            isStreaming={isStreaming && !graphResponse}
            variant="vector"
          />

          {streamState.vectorChunks.length > 0 && (
            <ChunkViewer chunks={streamState.vectorChunks} />
          )}

          {evaluation?.vector && (
            <MetricsPanel evaluation={evaluation.vector} variant="vector" />
          )}
        </div>

        {/* Graph RAG Side */}
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-blue-500"></span>
            <h3 className="text-lg font-semibold text-blue-700">Graph RAG</h3>
            {evaluation && (
              <span className="ml-auto text-sm font-medium text-blue-600">
                Score: {evaluation.graph?.metrics.overall_score.toFixed(1)}/10
              </span>
            )}
          </div>

          <ResponseCard
            response={graphResponse}
            isStreaming={isStreaming && !vectorResponse}
            variant="graph"
          />

          {streamState.graphData && streamState.graphData.nodes.length > 0 && (
            <GraphViewer
              data={streamState.graphData}
              cypherQuery={streamState.cypherQuery}
            />
          )}

          {evaluation?.graph && (
            <MetricsPanel evaluation={evaluation.graph} variant="graph" />
          )}
        </div>
      </div>
    </div>
  );
}

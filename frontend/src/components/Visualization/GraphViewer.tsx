import { useState, useCallback, useMemo, useRef } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import type { GraphData, GraphNode } from '../../types';
import { ChevronDown, ChevronUp, Network, Code } from 'lucide-react';
import clsx from 'clsx';

interface GraphViewerProps {
  data: GraphData;
  cypherQuery?: string;
}

const NODE_COLORS: Record<string, string> = {
  Person: '#f97316', // orange
  Movie: '#3b82f6', // blue
  Genre: '#22c55e', // green
};

const NODE_SIZES: Record<string, number> = {
  Person: 8,
  Movie: 10,
  Genre: 6,
};

export default function GraphViewer({ data, cypherQuery }: GraphViewerProps) {
  const [isExpanded, setIsExpanded] = useState(true);
  const [showCypher, setShowCypher] = useState(false);
  const [hoveredNode, setHoveredNode] = useState<GraphNode | null>(null);
  const graphRef = useRef<any>(null);

  // Transform data for react-force-graph
  const graphData = useMemo(() => {
    const nodes = data.nodes.map((node) => {
      const label = node.labels[0] || 'Unknown';
      const name =
        (node.properties.name as string) ||
        (node.properties.title as string) ||
        node.id;
      return {
        id: node.id,
        name,
        label,
        color: NODE_COLORS[label] || '#94a3b8',
        size: NODE_SIZES[label] || 6,
        properties: node.properties,
      };
    });

    const nodeIds = new Set(nodes.map((n) => n.id));
    const links = data.relationships
      .filter((rel) => nodeIds.has(rel.start_node) && nodeIds.has(rel.end_node))
      .map((rel) => ({
        source: rel.start_node,
        target: rel.end_node,
        type: rel.type,
      }));

    return { nodes, links };
  }, [data]);

  const handleNodeHover = useCallback((node: any) => {
    if (node) {
      setHoveredNode({
        id: node.id,
        labels: [node.label],
        properties: node.properties,
      });
    } else {
      setHoveredNode(null);
    }
  }, []);

  const nodeCanvasObject = useCallback(
    (node: any, ctx: CanvasRenderingContext2D, globalScale: number) => {
      const label = node.name;
      const fontSize = 12 / globalScale;
      ctx.font = `${fontSize}px Sans-Serif`;

      // Draw node
      ctx.beginPath();
      ctx.arc(node.x, node.y, node.size, 0, 2 * Math.PI);
      ctx.fillStyle = node.color;
      ctx.fill();

      // Draw label
      if (globalScale > 0.5) {
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillStyle = '#1e293b';
        ctx.fillText(
          label.length > 15 ? label.slice(0, 15) + '...' : label,
          node.x,
          node.y + node.size + fontSize
        );
      }
    },
    []
  );

  return (
    <div className="bg-white rounded-lg border border-blue-100 overflow-hidden">
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full px-4 py-3 flex items-center justify-between bg-blue-50/50 hover:bg-blue-50 transition-colors"
      >
        <div className="flex items-center gap-2">
          <Network className="w-4 h-4 text-blue-600" />
          <span className="font-medium text-slate-700">
            Graph Visualization ({data.nodes.length} nodes, {data.relationships.length} edges)
          </span>
        </div>
        {isExpanded ? (
          <ChevronUp className="w-4 h-4 text-slate-400" />
        ) : (
          <ChevronDown className="w-4 h-4 text-slate-400" />
        )}
      </button>

      {isExpanded && (
        <div className="p-3">
          {/* Cypher Query Toggle */}
          {cypherQuery && (
            <div className="mb-3">
              <button
                onClick={() => setShowCypher(!showCypher)}
                className="flex items-center gap-2 text-sm text-blue-600 hover:text-blue-700"
              >
                <Code className="w-4 h-4" />
                <span>{showCypher ? 'Hide' : 'Show'} Cypher Query</span>
              </button>
              {showCypher && (
                <pre className="mt-2 p-3 bg-slate-900 text-green-400 text-xs rounded overflow-x-auto">
                  {cypherQuery}
                </pre>
              )}
            </div>
          )}

          {/* Graph Canvas */}
          <div className="h-64 border border-slate-200 rounded bg-slate-50 relative">
            <ForceGraph2D
              ref={graphRef}
              graphData={graphData}
              nodeCanvasObject={nodeCanvasObject}
              nodePointerAreaPaint={(node: any, color, ctx) => {
                ctx.beginPath();
                ctx.arc(node.x, node.y, node.size + 5, 0, 2 * Math.PI);
                ctx.fillStyle = color;
                ctx.fill();
              }}
              linkColor={() => '#cbd5e1'}
              linkWidth={1.5}
              linkDirectionalArrowLength={4}
              linkDirectionalArrowRelPos={1}
              onNodeHover={handleNodeHover}
              cooldownTicks={50}
              width={undefined}
              height={256}
            />

            {/* Legend */}
            <div className="absolute bottom-2 left-2 bg-white/90 rounded px-2 py-1 text-xs flex gap-3">
              <span className="flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-orange-500"></span>
                Person
              </span>
              <span className="flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-blue-500"></span>
                Movie
              </span>
              <span className="flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-green-500"></span>
                Genre
              </span>
            </div>

            {/* Hover Info */}
            {hoveredNode && (
              <div className="absolute top-2 right-2 bg-white shadow-lg rounded p-2 text-xs max-w-[200px]">
                <div className="font-medium text-slate-700">
                  {(hoveredNode.properties.name as string) ||
                    (hoveredNode.properties.title as string)}
                </div>
                <div className="text-slate-500">{hoveredNode.labels[0]}</div>
                {hoveredNode.properties.year && (
                  <div className="text-slate-400">
                    Year: {hoveredNode.properties.year as number}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

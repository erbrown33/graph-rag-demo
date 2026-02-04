import { useState } from 'react';
import type { RetrievedChunk } from '../../types';
import { ChevronDown, ChevronUp, FileText } from 'lucide-react';
import clsx from 'clsx';

interface ChunkViewerProps {
  chunks: RetrievedChunk[];
}

export default function ChunkViewer({ chunks }: ChunkViewerProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  const [selectedChunk, setSelectedChunk] = useState<number | null>(null);

  const displayChunks = isExpanded ? chunks : chunks.slice(0, 3);

  return (
    <div className="bg-white rounded-lg border border-orange-100 overflow-hidden">
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full px-4 py-3 flex items-center justify-between bg-orange-50/50 hover:bg-orange-50 transition-colors"
      >
        <div className="flex items-center gap-2">
          <FileText className="w-4 h-4 text-orange-600" />
          <span className="font-medium text-slate-700">
            Retrieved Chunks ({chunks.length})
          </span>
        </div>
        {isExpanded ? (
          <ChevronUp className="w-4 h-4 text-slate-400" />
        ) : (
          <ChevronDown className="w-4 h-4 text-slate-400" />
        )}
      </button>

      <div className="p-3 space-y-2">
        {displayChunks.map((chunk, index) => (
          <div
            key={chunk.id}
            className={clsx(
              'p-3 rounded border cursor-pointer transition-all',
              selectedChunk === index
                ? 'border-orange-300 bg-orange-50'
                : 'border-slate-200 hover:border-orange-200'
            )}
            onClick={() => setSelectedChunk(selectedChunk === index ? null : index)}
          >
            <div className="flex items-start justify-between gap-2 mb-2">
              <span className="text-xs font-medium text-slate-500">
                #{index + 1}
              </span>
              <span className="text-xs px-2 py-0.5 bg-orange-100 text-orange-700 rounded-full">
                {(chunk.score * 100).toFixed(1)}% match
              </span>
            </div>
            <p
              className={clsx(
                'text-sm text-slate-700',
                selectedChunk !== index && 'line-clamp-2'
              )}
            >
              {chunk.text}
            </p>
            {selectedChunk === index && chunk.metadata && (
              <div className="mt-2 pt-2 border-t border-slate-200">
                <p className="text-xs text-slate-500">
                  {Object.entries(chunk.metadata)
                    .filter(([_, v]) => v)
                    .map(([k, v]) => `${k}: ${v}`)
                    .join(' • ')}
                </p>
              </div>
            )}
          </div>
        ))}

        {!isExpanded && chunks.length > 3 && (
          <button
            onClick={() => setIsExpanded(true)}
            className="w-full py-2 text-sm text-orange-600 hover:text-orange-700"
          >
            Show {chunks.length - 3} more chunks...
          </button>
        )}
      </div>
    </div>
  );
}

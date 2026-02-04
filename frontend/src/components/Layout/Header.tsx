import { Database, GitCompare } from 'lucide-react';

export default function Header() {
  return (
    <header className="bg-white border-b border-slate-200 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2">
              <Database className="w-8 h-8 text-blue-600" />
              <GitCompare className="w-6 h-6 text-orange-500 -ml-2" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-slate-800">
                Graph RAG Demo
              </h1>
              <p className="text-sm text-slate-500">
                Vector vs Graph Retrieval Comparison
              </p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 text-sm">
              <span className="flex items-center gap-1">
                <span className="w-3 h-3 rounded-full bg-orange-500"></span>
                <span className="text-slate-600">Vector RAG</span>
              </span>
              <span className="text-slate-300">|</span>
              <span className="flex items-center gap-1">
                <span className="w-3 h-3 rounded-full bg-blue-500"></span>
                <span className="text-slate-600">Graph RAG</span>
              </span>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}

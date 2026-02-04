import type { EvaluationResult } from '../../types';
import clsx from 'clsx';
import { AlertTriangle, CheckCircle } from 'lucide-react';

interface MetricsPanelProps {
  evaluation: EvaluationResult;
  variant: 'vector' | 'graph';
}

function MetricBar({ label, value, max = 10 }: { label: string; value: number; max?: number }) {
  const percentage = (value / max) * 100;
  const color =
    percentage >= 70 ? 'bg-green-500' : percentage >= 40 ? 'bg-yellow-500' : 'bg-red-500';

  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs">
        <span className="text-slate-600">{label}</span>
        <span className="font-medium">{value.toFixed(1)}</span>
      </div>
      <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
        <div
          className={clsx('h-full rounded-full transition-all', color)}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}

export default function MetricsPanel({ evaluation, variant }: MetricsPanelProps) {
  const { metrics, hallucinated_claims, missing_information } = evaluation;
  const borderColor = variant === 'vector' ? 'border-orange-100' : 'border-blue-100';
  const bgColor = variant === 'vector' ? 'bg-orange-50/30' : 'bg-blue-50/30';

  return (
    <div className={clsx('rounded-lg border p-4 space-y-4', borderColor, bgColor)}>
      <h4 className="font-medium text-slate-700">Evaluation Metrics</h4>

      <div className="space-y-3">
        <MetricBar label="Factual Accuracy" value={metrics.factual_accuracy} />
        <MetricBar label="Groundedness" value={metrics.groundedness} />
        <MetricBar label="Completeness" value={metrics.completeness} />
        <MetricBar label="Consistency" value={metrics.consistency} />
      </div>

      {hallucinated_claims.length > 0 && (
        <div className="pt-2 border-t border-slate-200">
          <div className="flex items-center gap-2 text-red-600 text-sm font-medium mb-2">
            <AlertTriangle className="w-4 h-4" />
            <span>Potential Hallucinations ({hallucinated_claims.length})</span>
          </div>
          <ul className="text-xs text-slate-600 space-y-1">
            {hallucinated_claims.slice(0, 3).map((claim, i) => (
              <li key={i} className="flex items-start gap-1">
                <span className="text-red-400">•</span>
                <span>{claim}</span>
              </li>
            ))}
            {hallucinated_claims.length > 3 && (
              <li className="text-slate-400">
                ...and {hallucinated_claims.length - 3} more
              </li>
            )}
          </ul>
        </div>
      )}

      {hallucinated_claims.length === 0 && (
        <div className="flex items-center gap-2 text-green-600 text-sm">
          <CheckCircle className="w-4 h-4" />
          <span>No hallucinations detected</span>
        </div>
      )}
    </div>
  );
}

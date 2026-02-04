import clsx from 'clsx';
import ReactMarkdown from 'react-markdown';

interface ResponseCardProps {
  response: string;
  isStreaming: boolean;
  variant: 'vector' | 'graph';
}

export default function ResponseCard({
  response,
  isStreaming,
  variant,
}: ResponseCardProps) {
  const borderColor = variant === 'vector' ? 'border-orange-200' : 'border-blue-200';
  const bgColor = variant === 'vector' ? 'bg-orange-50/50' : 'bg-blue-50/50';

  return (
    <div
      className={clsx(
        'bg-white rounded-lg border-2 p-4 min-h-[200px]',
        borderColor,
        !response && 'flex items-center justify-center'
      )}
    >
      {response ? (
        <div className={clsx('prose prose-sm max-w-none', isStreaming && 'streaming-cursor')}>
          <ReactMarkdown>{response}</ReactMarkdown>
        </div>
      ) : isStreaming ? (
        <div className="flex items-center gap-2 text-slate-400">
          <div className="flex gap-1">
            <span className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
            <span className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
            <span className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
          </div>
          <span>Generating response...</span>
        </div>
      ) : (
        <span className="text-slate-400">Waiting for response...</span>
      )}
    </div>
  );
}

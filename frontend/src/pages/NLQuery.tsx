// Fixed NLQuery file
import React, { useState } from 'react';
import { Code, Table, Play, AlertTriangle } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { useUIState } from '../context/UIContext';
import { submitNLQuery } from '@/pilotApi';

const NLQuery: React.FC = () => {
  const { nlQueryText, setNlQueryText } = useUIState();
  const [triggerQuery, setTriggerQuery] = useState(false);

  // useQuery will cache the results based on the query string.
  // Manually refetching or triggering is handled by the queryKey.
  const { data: result, isLoading, refetch, isError } = useQuery({
    queryKey: ['nl-query-result', nlQueryText],
    queryFn: () => submitNLQuery(nlQueryText),
    enabled: triggerQuery, 
    staleTime: Infinity, 
  });

  const handleQuery = () => {
    if (!nlQueryText.trim()) return;
    setTriggerQuery(true);
    refetch();
  };

  return (
    <div className="p-10 max-w-7xl mx-auto">
      <header className="mb-10">
        <h1 className="text-3xl font-bold text-white mb-2">Natural Language Query</h1>
        <p className="text-slate-400">Query the pilot database using natural language!</p>
      </header>

      <div className="glass-panel p-8 rounded-2xl mb-8 flex flex-col items-center">
        <textarea
          value={nlQueryText}
          onChange={(e) => setNlQueryText(e.target.value)}
          placeholder="e.g., 'Find A320 pilots with > 1000 flight hours' or 'Who is available for a flight tonight?'"
          className="w-full bg-slate-800/40 border border-slate-700 rounded-xl p-6 text-white text-lg focus:outline-none focus:ring-2 focus:ring-blue-500/50 transition-all min-h-[120px] mb-6"
        />
        <button
          onClick={handleQuery}
          disabled={isLoading}
          className="bg-blue-600 hover:bg-blue-500 text-white px-8 py-3 rounded-xl flex items-center gap-3 font-bold text-lg transition-all disabled:opacity-50"
        >
          {isLoading ? (
            <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
          ) : (
            <Play size={20} fill="currentColor" />
          )}
          Execute Query
        </button>
      </div>

      {isError && (
        <div className="bg-rose-500/10 border border-rose-500/20 rounded-2xl p-6 text-rose-400 mb-8 flex items-center gap-3">
          <AlertTriangle size={20} />
          <span>Error executing query. Please check your connectivity and try again.</span>
        </div>
      )}

      {result && (
        <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
          <div className="glass-panel p-6 rounded-2xl border-blue-500/30">
            <h2 className="text-sm font-bold text-blue-400 uppercase tracking-widest mb-4 flex items-center gap-2">
              <Code size={16} />
              Generated SQL Query
            </h2>
            <div className="bg-slate-900 rounded-xl p-4 font-mono text-emerald-400 text-sm overflow-x-auto whitespace-pre">
              {result.generated_sql}
            </div>
            <p className="mt-4 text-slate-400 text-sm italic">"{result.explanation}"</p>
          </div>

          <div className="glass-panel p-6 rounded-2xl">
            <h2 className="text-sm font-bold text-emerald-400 uppercase tracking-widest mb-4 flex items-center gap-2">
              <Table size={16} />
              Query Results ({result.result_count})
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse">
                <thead>
                  <tr className="border-b border-slate-700">
                    {result.results.length > 0 && Object.keys(result.results[0]).map((key) => (
                      <th key={key} className="text-left py-4 px-4 text-xs font-bold text-slate-500 uppercase tracking-widest">
                        {key.replace('_', ' ')}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {result.results.map((row: any, i: number) => (
                    <tr key={i} className="border-b border-slate-800/50 hover:bg-slate-700/20 transition-colors">
                      {Object.values(row).map((val: any, j: number) => (
                        <td key={j} className="py-4 px-4 text-sm text-slate-300">
                          {typeof val === 'object' ? JSON.stringify(val) : String(val)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default NLQuery;

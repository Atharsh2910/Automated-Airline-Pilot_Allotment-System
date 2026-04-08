import { useState } from 'react';
import { FileText, ShieldCheck, AlertTriangle, ChevronDown, ChevronUp, Zap } from 'lucide-react';
import { getRegulations, getDashboardStats } from '../pilotApi';
import { useQuery } from '@tanstack/react-query';

export default function Regulations() {
  const [expanded, setExpanded] = useState<number | null>(null);

  const { data: rules = [], isLoading } = useQuery({
    queryKey: ['regulations'],
    queryFn: getRegulations,
  });

  const { data: stats } = useQuery({
    queryKey: ['dashboard_stats'],
    queryFn: getDashboardStats,
  });

  const isSimActive = stats?.active_rule_set?.includes('Active');

  const categoryColors: Record<string, string> = {
    hours: 'bg-blue-500/15 text-blue-400 border-blue-500/20',
    rest: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/20',
    night_ops: 'bg-purple-500/15 text-purple-400 border-purple-500/20',
    compliance: 'bg-flight-500/15 text-flight-400 border-flight-500/20',
  };

  return (
    <div className="p-10 max-w-7xl mx-auto">
      <header className="mb-10 flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2 flex items-center gap-3">
            <FileText className="text-flight-400" size={30} /> DGCA Regulations
          </h1>
          <p className="text-slate-400">Current regulatory rules governing pilot allocations.</p>
        </div>
        <div className="text-right">
          <span className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">Effective Rule Set</span>
          <p className={`font-bold flex items-center justify-end gap-2 ${isSimActive ? 'text-amber-400' : 'text-flight-400'}`}>
            {isSimActive && <Zap size={14} fill="currentColor" />}
            {stats?.active_rule_set || 'Standard Regulations'}
          </p>
        </div>
      </header>

      {isLoading ? (
        <div className="flex items-center justify-center py-24">
          <div className="w-8 h-8 border-4 border-flight-500 border-t-white rounded-full animate-spin" />
        </div>
      ) : rules.length === 0 ? (
        <div className="glass-panel rounded-2xl p-12 text-center text-slate-500">
          <FileText size={40} className="mx-auto mb-4 opacity-30" />
          No regulations loaded.
        </div>
      ) : (
        <div className="space-y-4">
          {rules.map((rule: any) => {
            const colorClass = categoryColors[rule.category] || categoryColors['compliance'];
            const isOpen = expanded === rule.rule_id;
            return (
              <div key={rule.rule_id} className="glass-panel rounded-2xl overflow-hidden">
                <button
                  className="w-full flex items-center justify-between p-6 text-left hover:bg-slate-800/20 transition-colors"
                  onClick={() => setExpanded(isOpen ? null : rule.rule_id)}
                >
                  <div className="flex items-center gap-4">
                    <div className="p-2.5 rounded-xl bg-flight-700/40 border border-flight-600/30">
                      <ShieldCheck className="text-flight-400" size={20} />
                    </div>
                    <div>
                      <p className="font-bold text-white">{rule.description}</p>
                      <p className="text-xs text-slate-500 mt-0.5">Rule #{rule.rule_id}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3 shrink-0 ml-4">
                    <span className={`text-xs font-bold px-3 py-1 rounded-full border ${colorClass}`}>
                      {rule.category || 'General'}
                    </span>
                    {isOpen ? <ChevronUp size={16} className="text-slate-400" /> : <ChevronDown size={16} className="text-slate-400" />}
                  </div>
                </button>

                {isOpen && (
                  <div className="px-6 pb-6 pt-2 border-t border-slate-800/50">
                    <div className="grid sm:grid-cols-2 gap-4 mt-4">
                      {rule.max_duty_hours !== undefined && (
                        <div className="bg-slate-800/40 rounded-xl p-4 border border-slate-700/50">
                          <p className="text-xs text-slate-500 uppercase font-bold tracking-widest mb-1">Max Duty Hours</p>
                          <p className="text-2xl font-bold text-white">{rule.max_duty_hours}h</p>
                        </div>
                      )}
                      {rule.min_rest_hours !== undefined && (
                        <div className="bg-slate-800/40 rounded-xl p-4 border border-slate-700/50">
                          <p className="text-xs text-slate-500 uppercase font-bold tracking-widest mb-1">Min Rest Hours</p>
                          <p className="text-2xl font-bold text-white">{rule.min_rest_hours}h</p>
                        </div>
                      )}
                      {rule.max_weekly_hours !== undefined && (
                        <div className="bg-slate-800/40 rounded-xl p-4 border border-slate-700/50">
                          <p className="text-xs text-slate-500 uppercase font-bold tracking-widest mb-1">Max Weekly Hours</p>
                          <p className="text-2xl font-bold text-white">{rule.max_weekly_hours}h</p>
                        </div>
                      )}
                      {rule.max_monthly_hours !== undefined && (
                        <div className="bg-slate-800/40 rounded-xl p-4 border border-slate-700/50">
                          <p className="text-xs text-slate-500 uppercase font-bold tracking-widest mb-1">Max Monthly Hours</p>
                          <p className="text-2xl font-bold text-white">{rule.max_monthly_hours}h</p>
                        </div>
                      )}
                      {rule.recency_days !== undefined && (
                        <div className="bg-slate-800/40 rounded-xl p-4 border border-slate-700/50">
                          <p className="text-xs text-slate-500 uppercase font-bold tracking-widest mb-1">Recency Limit</p>
                          <p className="text-2xl font-bold text-white">{rule.recency_days} Days</p>
                        </div>
                      )}
                      {rule.night_landings_cap !== undefined && (
                        <div className="bg-slate-800/40 rounded-xl p-4 border border-slate-700/50">
                          <p className="text-xs text-slate-500 uppercase font-bold tracking-widest mb-1">Night Landing Cap</p>
                          <p className="text-2xl font-bold text-white">{rule.night_landings_cap}</p>
                        </div>
                      )}
                    </div>
                    {rule.is_simulation && (
                      <div className="mt-4 flex items-center gap-2 text-amber-400 text-sm">
                        <AlertTriangle size={14} /> This is a simulation rule set — not active in baseline mode.
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

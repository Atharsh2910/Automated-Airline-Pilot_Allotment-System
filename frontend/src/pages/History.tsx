import { useState, useEffect } from 'react';
import { History as HistoryIcon, CheckCircle2, XCircle, Clock, ChevronLeft, ChevronRight } from 'lucide-react';
import { getAllocationHistory } from '@/pilotApi';

export default function History() {
  const [allocations, setAllocations] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState('');
  const PAGE_SIZE = 20;

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE) });
    if (statusFilter) params.append('status', statusFilter);
    getAllocationHistory(params.toString())
      .then(data => {
        setAllocations(data.allocations || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [page, statusFilter]);

  const statusStyles: Record<string, string> = {
    Confirmed: 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/20',
    Pending: 'bg-amber-500/15 text-amber-400 border border-amber-500/20',
    Declined: 'bg-rose-500/15 text-rose-400 border border-rose-500/20',
    Cancelled: 'bg-slate-500/15 text-slate-400 border border-slate-500/20',
  };

  const statusIcon = (s: string) => {
    if (s === 'Confirmed') return <CheckCircle2 size={12} />;
    if (s === 'Declined') return <XCircle size={12} />;
    return <Clock size={12} />;
  };

  return (
    <div className="p-10 max-w-7xl mx-auto">
      <header className="mb-10 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2 flex items-center gap-3">
            <HistoryIcon className="text-flight-400" size={30} /> Allocation History
          </h1>
          <p className="text-slate-400">Full audit trail of all pilot allocation decisions.</p>
        </div>
        <select
          value={statusFilter}
          onChange={e => { setStatusFilter(e.target.value); setPage(1); }}
          className="bg-slate-800 border border-slate-700 text-white rounded-xl px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-flight-500/50"
        >
          <option value="">All Statuses</option>
          <option>Confirmed</option>
          <option>Pending</option>
          <option>Declined</option>
          <option>Cancelled</option>
        </select>
      </header>

      <div className="glass-panel rounded-2xl overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-24">
            <div className="w-8 h-8 border-4 border-flight-500 border-t-white rounded-full animate-spin" />
          </div>
        ) : allocations.length === 0 ? (
          <div className="text-center py-24 text-slate-500">No allocation records found.</div>
        ) : (
          <>
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-800/60 text-slate-400 text-xs uppercase tracking-widest">
                <tr>
                  <th className="px-6 py-4">Pilot</th>
                  <th className="px-6 py-4">Flight</th>
                  <th className="px-6 py-4">Date</th>
                  <th className="px-6 py-4">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {allocations.map((a: any) => (
                  <tr key={a.allocation_id} className="hover:bg-slate-800/30 transition-colors">
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-flight-700 flex items-center justify-center font-bold text-white text-xs border border-flight-600">
                          {(a.pilots?.name || 'P').charAt(0)}
                        </div>
                        <div>
                          <p className="font-semibold text-white">{a.pilots?.name || '—'}</p>
                          <p className="text-xs text-slate-500">{a.pilots?.rank}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <span className="font-mono font-bold text-flight-400">{a.flights?.flight_number || '—'}</span>
                    </td>
                    <td className="px-6 py-4 text-slate-400">
                      {a.allocation_date || '—'}
                    </td>
                    <td className="px-6 py-4">
                      <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold ${statusStyles[a.status] || statusStyles['Cancelled']}`}>
                        {statusIcon(a.status)} {a.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-6 py-4 flex items-center justify-between border-t border-slate-800/60">
              <span className="text-sm text-slate-500">Page {page}</span>
              <div className="flex gap-2">
                <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="p-2 rounded-lg bg-slate-800 text-slate-400 hover:text-white disabled:opacity-40 transition">
                  <ChevronLeft size={16} />
                </button>
                <button onClick={() => setPage(p => p + 1)} disabled={allocations.length < PAGE_SIZE} className="p-2 rounded-lg bg-slate-800 text-slate-400 hover:text-white disabled:opacity-40 transition">
                  <ChevronRight size={16} />
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

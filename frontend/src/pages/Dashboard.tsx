import { useState, useEffect } from 'react';
import { Users, AlertTriangle, CheckCircle2, Plane, Clock } from 'lucide-react';
import { getDashboardStats } from '../api';

export default function Dashboard() {
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDashboardStats().then(data => {
      setStats(data);
      setLoading(false);
    }).catch(err => {
      console.error(err);
      setLoading(false);
    });
  }, []);

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="w-8 h-8 border-4 border-flight-500 border-t-white rounded-full animate-spin"></div>
      </div>
    );
  }

  const statCards = [
    { label: 'Total Pilots', value: stats?.total_pilots || 0, icon: Users, color: 'text-blue-400', bg: 'bg-blue-400/10' },
    { label: 'Compliance Rate', value: `${stats?.compliance_rate || 0}%`, sub: 'Pilots meeting all rules', icon: CheckCircle2, color: 'text-emerald-400', bg: 'bg-emerald-400/10' },
    { label: 'High Risk Pilots', value: (stats?.risk_distribution?.HIGH || 0) + (stats?.risk_distribution?.ELEVATED || 0), icon: AlertTriangle, color: 'text-rose-400', bg: 'bg-rose-400/10' },
    { label: 'Current Allocations', value: stats?.total_allocations || 0, icon: Plane, color: 'text-purple-400', bg: 'bg-purple-400/10' },
  ];

  return (
    <div className="p-10 max-w-7xl mx-auto">
      <header className="mb-10 flex justify-between items-end">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Pilot Analytics Dashboard</h1>
          <p className="text-slate-400">DGCA compliance metrics and global overview.</p>
        </div>
        <div className="text-right">
          <span className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">Active Regulatory Framework</span>
          <p className="text-flight-400 font-bold">{stats?.active_rule_set || 'Standard DGCA Regulations'}</p>
        </div>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-10">
        {statCards.map((stat, i) => (
          <div key={i} className="glass-panel p-6 rounded-2xl flex flex-col relative overflow-hidden group">
            <div className={`absolute -right-6 -top-6 w-24 h-24 rounded-full blur-2xl transition-opacity opacity-50 group-hover:opacity-100 ${stat.bg}`}></div>
            <div className="flex justify-between items-start mb-4 relative z-10">
              <div className={`p-3 rounded-xl ${stat.bg}`}>
                <stat.icon className={stat.color} size={24} />
              </div>
            </div>
            <div className="relative z-10">
              <h3 className="text-4xl font-bold text-white mb-1">{stat.value}</h3>
              <p className="text-slate-400 font-medium">{stat.label}</p>
              {stat.sub && <p className="text-xs text-emerald-400 mt-1">{stat.sub}</p>}
            </div>
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-8">
        <div className="glass-panel rounded-2xl p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-xl font-bold text-white flex items-center gap-2">
              <Clock className="text-flight-400" size={20} />
              Upcoming Flights
            </h2>
            <span className="text-sm text-flight-400 bg-flight-400/10 px-3 py-1 rounded-full font-medium">Pending Approvals</span>
          </div>
          <div className="space-y-4">
            {stats?.upcoming_flights?.map((flight: any, i: number) => (
              <div key={i} className="flex justify-between items-center p-4 rounded-xl bg-flight-800/50 border border-flight-700/50 hover:bg-flight-700/30 transition-colors">
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 rounded-full bg-slate-800 flex items-center justify-center font-bold text-white border border-slate-700">
                    {flight.flight_number.substring(0, 2)}
                  </div>
                  <div>
                    <h4 className="font-bold text-white">{flight.flight_number}</h4>
                    <p className="text-sm text-slate-400">{flight.routes?.source} → {flight.routes?.destination}</p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="font-medium text-white">{new Date(flight.departure_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</p>
                  <p className="text-xs text-slate-400">{new Date(flight.departure_time).toLocaleDateString()}</p>
                </div>
              </div>
            ))}
            {(!stats?.upcoming_flights || stats.upcoming_flights.length === 0) && (
              <div className="text-center py-8 text-slate-500">No upcoming flights found.</div>
            )}
          </div>
        </div>

        <div className="glass-panel rounded-2xl p-6">
          <h2 className="text-xl font-bold text-white mb-6">Recent Allocations</h2>
          <div className="space-y-4">
            {stats?.recent_allocations?.map((alloc: any, i: number) => (
              <div key={i} className="flex justify-between items-center p-4 rounded-xl bg-flight-800/50 border border-flight-700/50">
                <div>
                  <h4 className="font-bold text-white flex items-center gap-2">
                    {alloc.pilots?.name}
                    <span className="text-xs px-2 py-0.5 rounded-md bg-flight-600 text-flight-100">{alloc.pilots?.rank}</span>
                  </h4>
                  <p className="text-sm text-slate-400 mt-1">Flight {alloc.flights?.flight_number} • {alloc.flights?.routes?.source}</p>
                </div>
                <div>
                  <span className={`px-3 py-1 rounded-full text-xs font-bold ${alloc.status === 'Confirmed' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/20' :
                      alloc.status === 'Pending' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/20' :
                        'bg-rose-500/20 text-rose-400 border border-rose-500/20'
                    }`}>
                    {alloc.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

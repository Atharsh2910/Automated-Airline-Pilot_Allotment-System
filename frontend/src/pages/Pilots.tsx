import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Search, Plus, ShieldCheck } from 'lucide-react';

const Pilots: React.FC = () => {
  const [pilots, setPilots] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  const fetchPilots = async () => {
    try {
      const res = await axios.get('http://localhost:8000/api/v1/pilots');
      setPilots(res.data);
      setLoading(false);
    } catch (err) {
      console.error(err);
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPilots();
  }, []);

  const filteredPilots = pilots.filter(p => 
    p.name.toLowerCase().includes(search.toLowerCase()) || 
    p.rank.toLowerCase().includes(search.toLowerCase())
  );

  if (loading) return <div className="p-10 text-white">Loading Pilots...</div>;

  return (
    <div className="p-10 max-w-7xl mx-auto">
      <header className="mb-10 flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Pilot Management</h1>
          <p className="text-slate-400">View and manage pilot certificates, ratings, and compliance status.</p>
        </div>
        <button className="bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-xl flex items-center gap-2 font-bold transition-all">
          <Plus size={18} />
          Add Pilot
        </button>
      </header>

      <div className="mb-8 relative">
        <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500" size={20} />
        <input 
          type="text" 
          placeholder="Search pilots by name, rank, or license..." 
          className="w-full bg-slate-800/50 border border-slate-700 rounded-2xl py-4 pl-12 pr-4 text-white focus:outline-none focus:ring-2 focus:ring-blue-500/50 transition-all"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredPilots.map((pilot) => (
          <div key={pilot.pilot_id} className="glass-panel p-6 rounded-2xl hover:border-slate-500 transition-all cursor-pointer group">
            <div className="flex justify-between items-start mb-4">
              <div className="w-12 h-12 bg-slate-700 rounded-full flex items-center justify-center text-xl font-bold text-white border border-slate-600">
                {pilot.name.charAt(0)}
              </div>
              <div className="flex gap-2">
                <span className="text-[10px] font-bold px-2 py-1 bg-slate-800 text-slate-400 rounded-md border border-slate-700">
                  {pilot.rank}
                </span>
              </div>
            </div>

            <h3 className="text-xl font-bold text-white mb-1 group-hover:text-blue-400 transition-colors">{pilot.name}</h3>
            <p className="text-xs text-slate-500 mb-6 font-mono uppercase tracking-wider">{pilot.license_no}</p>

            <div className="flex items-center justify-between border-t border-slate-800 pt-4 mt-auto">
              <div className="flex flex-col">
                <span className="text-[10px] text-slate-500 uppercase font-bold tracking-widest">Base</span>
                <span className="text-white font-medium text-sm">Delhi (DEL)</span>
              </div>
              <div className="text-right">
                <div className="flex items-center gap-1 text-emerald-400 text-xs font-bold">
                  <ShieldCheck size={14} />
                  Compliant
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default Pilots;

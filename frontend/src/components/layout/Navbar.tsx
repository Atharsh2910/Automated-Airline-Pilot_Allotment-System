import React, { useState, useEffect } from 'react';
import axios from 'axios';

const Navbar: React.FC = () => {
  const [isSimulating, setIsSimulating] = useState(false);
  const [ruleSetName, setRuleSetName] = useState('Loading...');

  const fetchConfig = async () => {
    try {
      const res = await axios.get('http://localhost:8000/api/v1/simulation/config');
      setIsSimulating(res.data.is_simulation_active);
      setRuleSetName(res.data.rule_set_name);
    } catch (err) {
      console.error('Failed to fetch sim config', err);
    }
  };

  const toggleSimulation = async () => {
    const newState = !isSimulating;
    try {
      const res = await axios.post(`http://localhost:8000/api/v1/simulation/toggle?active=${newState}`);
      setIsSimulating(res.data.is_simulation_active);
      setRuleSetName(res.data.rule_set_name);
      // Reload page to refresh all stats across components
      window.location.reload();
    } catch (err) {
      alert('Failed to toggle simulation');
    }
  };

  useEffect(() => {
    fetchConfig();
  }, []);

  return (
    <nav className="bg-slate-900 text-white p-4 flex justify-between items-center border-b border-slate-700 shadow-xl">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 bg-blue-600 rounded-lg flex items-center justify-center font-bold text-xl shadow-lg shadow-blue-500/20">
          A
        </div>
        <div>
          <h1 className="font-bold text-lg tracking-tight">Automated Pilot Allotment System</h1>
          <p className="text-[10px] text-slate-400 uppercase tracking-widest font-semibold">Intelligent Copilot</p>
        </div>
      </div>

      <div className="flex items-center gap-6">
        <div className="flex flex-col items-end">
          <span className={`text-[10px] font-bold uppercase ${isSimulating ? 'text-amber-400' : 'text-emerald-400'}`}>
            {isSimulating ? '🚀 Simulation Mode Active' : '✅ Baseline Mode'}
          </span>
          <span className="text-xs text-slate-300 italic">{ruleSetName}</span>
        </div>

        <button
          onClick={toggleSimulation}
          className={`px-4 py-2 rounded-full text-xs font-bold transition-all duration-300 shadow-lg ${
            isSimulating 
              ? 'bg-amber-500 hover:bg-amber-400 text-slate-900 shadow-amber-500/20' 
              : 'bg-slate-700 hover:bg-slate-600 text-white shadow-black/20'
          }`}
        >
          {isSimulating ? 'Disable Simulation' : 'Enable Simulation'}
        </button>
      </div>
    </nav>
  );
};

export default Navbar;

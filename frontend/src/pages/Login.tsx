import { useState } from 'react';
import { Plane, Lock, User, AlertCircle } from 'lucide-react';
import { supabase } from '../lib/supabase';

interface LoginProps {
  onLogin: (status: boolean) => void;
}

export default function Login({ onLogin }: LoginProps) {
  const [userId, setUserId] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const { data, error: authError } = await supabase.auth.signInWithPassword({
        email: userId,
        password: password,
      });

      if (authError) {
        throw authError;
      }

      if (data.user) {
        onLogin(true);
      }
    } catch (err: any) {
      console.error('Login error:', err);
      setError(err.message || 'Invalid credentials. Please contact IT support.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-flight-900 relative overflow-hidden">
      {/* Background aesthetics */}
      <div className="absolute inset-0 bg-[url('https://images.unsplash.com/photo-1542296332-2e4473faf563?q=80&w=2670&auto=format&fit=crop')] opacity-[0.05] bg-cover bg-center pointer-events-none" />
      <div className="absolute -top-[30%] -right-[10%] w-[70%] h-[70%] bg-flight-600/20 rounded-full blur-[120px]" />
      <div className="absolute -bottom-[30%] -left-[10%] w-[60%] h-[60%] bg-blue-600/10 rounded-full blur-[100px]" />

      <div className="w-full max-w-md z-10 p-6">
        <div className="glass-panel rounded-3xl p-8 shadow-2xl border border-flight-700/60 relative overflow-hidden">

          <div className="flex flex-col items-center mb-8">
            <div className="bg-flight-500 p-3 rounded-2xl mb-4 shadow-lg shadow-flight-500/20">
              <Plane size={36} className="text-white" />
            </div>
            <h1 className="text-2xl font-bold text-white tracking-wide"> Dashboard</h1>
            <p className="text-slate-400 text-sm mt-1">Automated Pilot Allocation System</p>
          </div>

          <form onSubmit={handleLogin} className="space-y-5">
            {error && (
              <div className="bg-rose-500/10 border border-rose-500/20 text-rose-400 p-3 rounded-xl flex items-center gap-2 text-sm font-medium">
                <AlertCircle size={16} />
                {error}
              </div>
            )}

            <div>
              <label className="block text-slate-300 text-sm font-medium mb-1.5 ml-1">Admin ID</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-500">
                  <User size={18} />
                </div>
                <input
                  type="text"
                  value={userId}
                  onChange={(e) => setUserId(e.target.value)}
                  placeholder="admin@1"
                  required
                  className="w-full bg-flight-800/80 border border-flight-600/50 text-white pl-11 pr-4 py-3 rounded-xl focus:outline-none focus:border-flight-400 focus:bg-flight-800 transition-colors placeholder:text-slate-600"
                />
              </div>
            </div>

            <div>
              <label className="block text-slate-300 text-sm font-medium mb-1.5 ml-1">Password</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-500">
                  <Lock size={18} />
                </div>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="•••••••••"
                  required
                  className="w-full bg-flight-800/80 border border-flight-600/50 text-white pl-11 pr-4 py-3 rounded-xl focus:outline-none focus:border-flight-400 focus:bg-flight-800 transition-colors placeholder:text-slate-600"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading || !userId || !password}
              className="w-full bg-blue-600 hover:bg-blue-500 text-white font-bold py-3 px-4 rounded-xl transition-all disabled:opacity-50 flex justify-center items-center gap-2 mt-4 shadow-[0_0_15px_rgba(37,99,235,0.3)]"
            >
              {loading ? (
                <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                'Secure Login'
              )}
            </button>
          </form>

        </div>

        <p className="text-center mt-6 text-xs text-slate-500 font-medium tracking-wide flex justify-center items-center gap-2">
          <Lock size={12} /> Internal Authentication
        </p>
      </div>
    </div>
  );
}

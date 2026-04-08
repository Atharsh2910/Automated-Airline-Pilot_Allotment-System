import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Link, useLocation } from 'react-router-dom';
import {
  Plane,
  LayoutDashboard,
  MessageSquareText,
  Users,
  Code2,
  Settings,
  History as HistoryIcon,
  FileText,
  LogOut
} from 'lucide-react';

import Dashboard from './pages/Dashboard';
import ChatEngine from './pages/ChatEngine';
import Pilots from './pages/Pilots';
import NLQuery from './pages/NLQuery';
import Login from './pages/Login';
import History from './pages/History';
import Regulations from './pages/Regulations';
import Navbar from './components/layout/Navbar';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { UIProvider } from './context/UIContext';
import { supabase } from './lib/supabase';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5, // 5 minutes (data remains 'fresh' in memory)
      gcTime: 1000 * 60 * 30,    // 30 minutes (keep in cache even if unused)
      refetchOnWindowFocus: false,
    },
  },
});

function Sidebar() {
  const location = useLocation();
  const isActive = (path: string) =>
    location.pathname === path
      ? 'bg-blue-600/20 text-blue-400 border border-blue-600/30 font-bold'
      : 'text-slate-400 hover:bg-slate-800 hover:text-white border border-transparent';

  return (
    <div className="w-72 glass-panel border-r-0 h-screen flex flex-col pt-6 fixed left-0 top-0 overflow-hidden z-20">
      <div className="flex items-center gap-3 px-8 mb-12">
        <div className="bg-blue-600 p-2.5 rounded-xl shadow-lg shadow-blue-500/30">
          <Plane size={24} className="text-white transform -rotate-12" />
        </div>
        <div>
          <h1 className="font-extrabold text-lg text-white leading-tight tracking-tighter">PILOT<span className="text-blue-500">ALLOCATOR</span></h1>
          <p className="text-[10px] text-slate-500 font-bold uppercase tracking-widest"></p>
        </div>
      </div>

      <nav className="flex flex-col gap-2 px-4 flex-1">
        <Link to="/" className={`flex items-center gap-4 px-4 py-3.5 rounded-xl transition-all duration-300 ${isActive('/')}`}>
          <LayoutDashboard size={20} />
          <span className="text-sm">Dashboard</span>
        </Link>
        <Link to="/pilots" className={`flex items-center gap-4 px-4 py-3.5 rounded-xl transition-all duration-300 ${isActive('/pilots')}`}>
          <Users size={20} />
          <span className="text-sm">Pilot Management</span>
        </Link>
        <Link to="/chat" className={`flex items-center gap-4 px-4 py-3.5 rounded-xl transition-all duration-300 ${isActive('/chat')}`}>
          <MessageSquareText size={20} />
          <span className="text-sm">Pilot Allocation</span>
        </Link>
        <Link to="/query" className={`flex items-center gap-4 px-4 py-3.5 rounded-xl transition-all duration-300 ${isActive('/query')}`}>
          <Code2 size={20} />
          <span className="text-sm">NL to SQL Agent</span>
        </Link>

        <div className="mt-10 mb-4 px-4">
          <span className="text-[10px] font-bold text-slate-600 uppercase tracking-widest">Reporting</span>
        </div>
        <Link to="/history" className={`flex items-center gap-4 px-4 py-3.5 rounded-xl transition-all duration-300 ${isActive('/history')}`}>
          <HistoryIcon size={20} />
          <span className="text-sm">History</span>
        </Link>
        <Link to="/regulations" className={`flex items-center gap-4 px-4 py-3.5 rounded-xl transition-all duration-300 ${isActive('/regulations')}`}>
          <FileText size={20} />
          <span className="text-sm">Regulations</span>
        </Link>
      </nav>

      <div className="p-6 border-t border-slate-800/50 flex flex-col gap-3">
        <button className="flex items-center gap-3 text-slate-500 hover:text-white transition-all w-full text-sm font-medium group">
          <Settings size={18} className="group-hover:rotate-45 transition-transform" />
          Settings
        </button>
        <button 
          onClick={async () => {
            const { error } = await supabase.auth.signOut();
            if (error) console.error('Error logging out:', error);
            // The auth listener in App will handle state update
          }}
          className="flex items-center gap-3 text-rose-500/80 hover:text-rose-400 transition-all w-full text-sm font-bold mt-2"
        >
          <LogOut size={18} />
          Sign Out
        </button>
      </div>
    </div>
  );
}

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isLoadingSession, setIsLoadingSession] = useState(true);

  useEffect(() => {
    // Check initial session
    supabase.auth.getSession().then(({ data: { session } }) => {
      setIsAuthenticated(!!session);
      setIsLoadingSession(false);
    });

    // Listen for auth changes
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      setIsAuthenticated(!!session);
    });

    return () => subscription.unsubscribe();
  }, []);

  if (isLoadingSession) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <div className="w-10 h-10 border-4 border-blue-500 border-t-white rounded-full animate-spin"></div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Login onLogin={setIsAuthenticated} />;
  }

  return (
    <QueryClientProvider client={queryClient}>
      <UIProvider>
        <BrowserRouter>
          <div className="flex min-h-screen bg-slate-950 text-slate-200 selection:bg-blue-500/30 selection:text-blue-200">
            <Sidebar />
            <div className="flex-1 ml-72 flex flex-col min-h-screen">
              <Navbar />
              <main className="flex-1 relative overflow-y-auto">
                <div className="absolute inset-0 bg-gradient-to-br from-blue-600/5 via-transparent to-transparent pointer-events-none" />
                <div className="relative z-10 py-6">
                  <Routes>
                    <Route path="/" element={<Dashboard />} />
                    <Route path="/pilots" element={<Pilots />} />
                    <Route path="/chat" element={<ChatEngine />} />
                    <Route path="/query" element={<NLQuery />} />
                    <Route path="/history" element={<History />} />
                    <Route path="/regulations" element={<Regulations />} />
                  </Routes>
                </div>
              </main>
            </div>
          </div>
        </BrowserRouter>
      </UIProvider>
    </QueryClientProvider>
  );
}

export default App;

import { useState, useRef, useEffect, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Send, Bot, User, CheckCircle2, Search } from 'lucide-react';
import { 
  submitNLQuery, 
  findPilotsForFlight, 
  suggestPilot
} from '@/pilotApi';

type Message = {
  id: string;
  role: 'user' | 'ai';
  type: 'text' | 'allocations' | 'sql-result';
  content: string;
  data?: any;
};

const ChatEngine: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialFlight = searchParams.get('flight');
  
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      role: 'ai',
      type: 'text',
      content: initialFlight 
        ? `I see you want to allot a pilot for flight ${initialFlight}. Let me find the best available pilots for you.`
        : "Hello! I'm your Pilot Allocation Assistant. How can I help you today?"
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (initialFlight && messages.length === 1) {
      processQuery(`Find pilots for flight ${initialFlight}`);
    }
  }, [initialFlight]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const processQuery = useCallback(async (text: string) => {
    if (!text.trim()) return;

    const userMsg: Message = { id: Date.now().toString(), role: 'user', type: 'text', content: text };
    setMessages(prev => [...prev, userMsg]);
    setLoading(true);

    try {
      const flightMatch = text.match(/flight\s+([a-zA-Z0-9]+)/i);

      if (flightMatch) {
        const flightIdentifier = flightMatch[1];
        // Use findPilotsForFlight directly with recalculateRisk=true
        const res = await findPilotsForFlight(flightIdentifier, true, true);
        
        const trueFlightId = res.flight?.flight_id || parseInt(flightIdentifier);

        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'ai',
          type: 'allocations',
          content: res.justification || `Here are the best pilot recommendations for Flight ${flightIdentifier}:`,
          data: {
            pilots: res.pilots,
            flightId: trueFlightId,
            flightNumber: res.flight?.flight_number || flightIdentifier
          }
        }]);
      } else {
        const res = await submitNLQuery(text);
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'ai',
          type: 'sql-result',
          content: res.explanation || "Query executed successfully.",
          data: res
        }]);
      }
    } catch (error) {
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        role: 'ai',
        type: 'text',
        content: "I'm sorry, I encountered an error processing your request. Please try again."
      }]);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleSend = () => {
    processQuery(input);
    setInput('');
  };

  const handleSelection = async (pilotId: number, flightId: number, justification: string) => {
    try {
      setLoading(true);
      const res = await suggestPilot(pilotId, flightId, justification);
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        role: 'ai',
        type: 'text',
        content: `Allocation request for ${res.pilot_name || 'the pilot'} has been created and is pending approval.`
      }]);
    } catch (error) {
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        role: 'ai',
        type: 'text',
        content: "Failed to create allocation request."
      }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-80px)] max-w-5xl mx-auto p-4 md:p-8">
      <div 
        ref={scrollRef}
        className="flex-1 overflow-y-auto space-y-6 mb-6 pr-4 scroll-smooth"
      >
        {messages.map((msg) => (
          <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[85%] flex gap-4 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
              <div className={`w-10 h-10 rounded-2xl flex items-center justify-center shrink-0 border ${
                msg.role === 'user' ? 'bg-blue-600 border-blue-500' : 'bg-slate-800 border-slate-700'
              }`}>
                {msg.role === 'user' ? <User size={20} className="text-white" /> : <Bot size={20} className="text-blue-400" />}
              </div>
              <div className="space-y-4">
                <div className={`p-4 rounded-2xl ${
                  msg.role === 'user' 
                    ? 'bg-blue-600 text-white rounded-tr-none' 
                    : 'bg-slate-800/50 text-slate-200 border border-slate-700/50 rounded-tl-none'
                }`}>
                  <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                </div>

                {msg.type === 'allocations' && msg.data && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
                    {msg.data.pilots?.map((pilot: any) => (
                      <div key={pilot.pilot_id} className="glass-panel p-5 rounded-2xl border-slate-700/50 hover:border-blue-500/50 transition-all">
                        <div className="flex justify-between items-start mb-4">
                          <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-full bg-slate-700 flex items-center justify-center font-bold text-white border border-slate-600 text-sm">
                              {pilot.name?.charAt(0)}
                            </div>
                            <div>
                              <h4 className="font-bold text-white text-sm">{pilot.name}</h4>
                              <p className="text-[10px] text-slate-500 uppercase font-bold tracking-widest">{pilot.rank}</p>
                            </div>
                          </div>
                          <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                            pilot.risk_score < 30 ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' :
                            pilot.risk_score < 70 ? 'bg-amber-500/10 text-amber-400 border-amber-500/20' :
                            'bg-rose-500/10 text-rose-400 border-rose-500/20'
                          }`}>
                            Risk: {pilot.risk_score}%
                          </span>
                        </div>
                        
                        <div className="space-y-2 mb-4">
                          <div className="flex justify-between text-[11px]">
                            <span className="text-slate-500">Rest Hours</span>
                            <span className="text-white font-medium">{pilot.rest_hours}h</span>
                          </div>
                          <div className="flex justify-between text-[11px]">
                            <span className="text-slate-500">Weekly Duty</span>
                            <span className="text-white font-medium">{pilot.weekly_duty_hours}h / 35h</span>
                          </div>
                        </div>

                        <button 
                          onClick={() => handleSelection(pilot.pilot_id, msg.data.flightId, pilot.justification)}
                          className="w-full bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold py-2.5 rounded-xl transition-all flex items-center justify-center gap-2"
                        >
                          <CheckCircle2 size={14} />
                          Allot to {msg.data.flightNumber}
                        </button>
                      </div>
                    ))}
                  </div>
                )}

                {msg.type === 'sql-result' && msg.data && (
                  <div className="glass-panel p-4 rounded-2xl border-slate-700/50 max-w-full overflow-x-auto">
                    <div className="flex items-center gap-2 mb-4 text-xs font-bold text-slate-500 uppercase tracking-widest">
                      <Search size={14} /> Result Data
                    </div>
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-700/50">
                          {msg.data.results?.length > 0 && Object.keys(msg.data.results[0]).map(k => (
                            <th key={k} className="pb-2 px-2 text-slate-500">{k.replace('_', ' ')}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {msg.data.results?.slice(0, 5).map((row: any, i: number) => (
                          <tr key={i} className="border-b border-slate-800/30">
                            {Object.values(row).map((v: any, j: number) => (
                              <td key={j} className="py-2 px-2 text-slate-300">{String(v)}</td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    {msg.data.results?.length > 5 && (
                      <p className="mt-2 text-[10px] text-slate-500 italic">+ {msg.data.results.length - 5} more results</p>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-slate-800/50 border border-slate-700/50 p-4 rounded-2xl rounded-tl-none flex items-center gap-2">
              <div className="flex gap-1">
                <div className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                <div className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                <div className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-bounce"></div>
              </div>
              <span className="text-xs text-slate-400 font-medium ml-2">Analyzing data...</span>
            </div>
          </div>
        )}
      </div>

      <div className="relative group">
        <div className="absolute -inset-1 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-2xl blur opacity-25 group-focus-within:opacity-50 transition duration-1000"></div>
        <div className="relative flex items-center bg-slate-900 border border-slate-700 rounded-2xl overflow-hidden focus-within:border-blue-500/50 transition-all shadow-2xl">
          <input 
            type="text" 
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            placeholder="Ask anything about pilots or flights..." 
            className="flex-1 bg-transparent border-none py-4 px-6 text-white focus:outline-none placeholder:text-slate-500"
          />
          <button 
            onClick={handleSend}
            disabled={!input.trim() || loading}
            className="mr-3 p-3 bg-blue-600 hover:bg-blue-500 disabled:opacity-40 disabled:hover:bg-blue-600 text-white rounded-xl transition-all shadow-lg"
          >
            <Send size={20} />
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatEngine;

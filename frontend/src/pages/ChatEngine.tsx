import { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, CheckCircle2, XCircle, Search, FileText, AlertTriangle } from 'lucide-react';
import { submitNLQuery, findPilotsForFlight, suggestPilot, approveSuggestion, declineSuggestion } from '../api';

type Message = {
  id: string;
  role: 'user' | 'ai';
  type: 'text' | 'allocations' | 'sql-result';
  content: string;
  data?: any;
};

export default function ChatEngine() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      role: 'ai',
      type: 'text',
      content: 'Hello Admin. How may I help you?'
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim()) return;

    const userMsg: Message = { id: Date.now().toString(), role: 'user', type: 'text', content: input };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      // Very basic intent check: if they mention "find pilots for flight X", use allocation API explicitly.
      // Otherwise, use generic LangChain NL-to-SQL querying.
      const flightMatch = input.toLowerCase().match(/flight\s+(\d+)/);

      if (flightMatch) {
        const flightId = parseInt(flightMatch[1]);
        const res = await findPilotsForFlight(flightId, true);

        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'ai',
          type: 'allocations',
          content: `Here are the  recommendations for flight ${flightMatch[1]}. Please review the justifications below.`,
          data: { flightId, ...res }
        }]);
      } else {
        const res = await submitNLQuery(input);
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'ai',
          type: 'sql-result',
          content: res.explanation || 'Query executed successfully.',
          data: res
        }]);
      }
    } catch (err: any) {
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        role: 'ai',
        type: 'text',
        content: `Error processing request: ${err?.response?.data?.detail || err.message}`
      }]);
    }

    setLoading(false);
  };

  const handleAction = async (pilotId: number, flightId: number, justification: string, action: 'accept' | 'reject', msgId: string) => {
    try {
      // Update UI optimistically
      setMessages(prev => prev.map(m => {
        if (m.id === msgId && m.type === 'allocations') {
          const newData = { ...m.data };
          const pIdx = newData.recommendations.findIndex((p: any) => p.pilot_id === pilotId);
          if (pIdx > -1) {
            newData.recommendations[pIdx].status = action === 'accept' ? 'Approving...' : 'Rejecting...';
          }
          return { ...m, data: newData };
        }
        return m;
      }));

      // Human in the Loop: 
      // 1. Suggest pilot (Creates 'Pending' allocation)
      const suggestion = await suggestPilot(pilotId, flightId, justification);

      if (action === 'accept') {
        // 2. Approve suggestion (Changes status to 'Confirmed')
        await approveSuggestion(suggestion.allocation_id);
      } else {
        // or Decline suggestion (Changes status to 'Declined')
        await declineSuggestion(suggestion.allocation_id, 'Admin Rejected');
      }

      // Update UI 
      setMessages(prev => prev.map(m => {
        if (m.id === msgId && m.type === 'allocations') {
          const newData = { ...m.data };
          const pIdx = newData.recommendations.findIndex((p: any) => p.pilot_id === pilotId);
          if (pIdx > -1) {
            newData.recommendations[pIdx].action_taken = action;
            newData.recommendations[pIdx].status = action === 'accept' ? 'Confirmed in DB' : 'Declined in DB';
          }
          return { ...m, data: newData };
        }
        return m;
      }));

    } catch (err: any) {
      alert(`Action failed: ${err.message}`);
    }
  };

  return (
    <div className="flex flex-col h-full bg-flight-900 w-full max-w-5xl mx-auto">
      {/* Header */}
      <header className="p-6 pb-2 glass-panel border-b-flight-700/50 sticky top-0 z-20">
        <h1 className="text-xl font-bold text-white flex items-center gap-3">
          <Bot className="text-flight-400" />
          Pilot Allocation Assistant
        </h1>
        <p className="text-sm text-slate-400 mt-1 ml-9"></p>
      </header>

      {/* Chat Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {messages.map(msg => (
          <div key={msg.id} className={`flex gap-4 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>

            {msg.role === 'ai' && (
              <div className="w-10 h-10 rounded-full bg-flight-600 border border-flight-500 flex items-center justify-center shrink-0">
                <Bot size={20} className="text-flight-100" />
              </div>
            )}

            <div className={`max-w-[85%] rounded-2xl p-5 ${msg.role === 'user'
                ? 'bg-flight-500 text-white shadow-lg shadow-flight-500/20'
                : 'glass-panel'
              }`}>
              {msg.role === 'user' ? (
                <p className="text-[15px] font-medium leading-relaxed">{msg.content}</p>
              ) : (
                <div className="space-y-4 w-full text-slate-200">
                  <p className="text-[15px] font-medium leading-relaxed pb-3 border-b border-flight-700/50">{msg.content}</p>

                  {/* Generic NL-to-SQL Table Output */}
                  {msg.type === 'sql-result' && msg.data?.results?.length > 0 && (
                    <div className="mt-4 overflow-x-auto">
                      <div className="bg-flight-900 border border-flight-700/50 rounded-xl overflow-hidden p-1">
                        <div className="bg-flight-800 p-3 rounded-lg flex items-center justify-between mx-1 mt-1 mb-3">
                          <span className="text-xs font-mono text-emerald-400 flex items-center gap-2">
                            <Search size={14} /> Generated SQL:
                          </span>
                          <span className="text-xs text-slate-400">{msg.data.execution_time_ms}ms</span>
                        </div>
                        <p className="font-mono text-xs text-slate-300 px-4 pb-4">{msg.data.generated_sql}</p>
                      </div>

                      <table className="w-full text-left text-sm mt-4">
                        <thead className="bg-flight-800 text-slate-300">
                          <tr>
                            {Object.keys(msg.data.results[0]).map(k => <th key={k} className="p-3 font-medium">{k}</th>)}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-flight-800">
                          {msg.data.results.map((r: any, i: number) => (
                            <tr key={i} className="hover:bg-flight-800/50">
                              {Object.values(r).map((v: any, vi: number) => <td key={vi} className="p-3">{String(v)}</td>)}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  {/* AI Pilot Allocation with Justification & Accept/Reject */}
                  {msg.type === 'allocations' && msg.data?.recommendations && (
                    <div className="space-y-6 mt-6">
                      {msg.data.recommendations.map((pilot: any) => (
                        <div key={pilot.pilot_id} className="bg-flight-900 border border-flight-700 rounded-xl p-5 relative">
                          {/* Status Badge */}
                          {pilot.action_taken && (
                            <div className={`absolute top-0 right-0 -mt-3 -mr-3 px-4 py-1.5 rounded-full text-sm font-bold shadow-lg flex items-center gap-2 ${pilot.action_taken === 'accept' ? 'bg-emerald-500 text-white' : 'bg-rose-500 text-white'
                              }`}>
                              {pilot.action_taken === 'accept' ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
                              HUMAN {pilot.action_taken.toUpperCase()}ED
                            </div>
                          )}

                          <div className="flex flex-col lg:flex-row justify-between gap-6">

                            {/* Pilot Detail Group */}
                            <div className="flex-1 space-y-4">
                              <div className="flex items-center gap-4">
                                <div className="w-12 h-12 rounded-full bg-flight-700 flex items-center justify-center font-bold text-white uppercase border border-flight-600">
                                  {pilot.pilot_name.substring(0, 2)}
                                </div>
                                <div>
                                  <h3 className="text-xl font-bold text-white flex items-center gap-2">
                                    {pilot.pilot_name}
                                    <span className="text-xs bg-flight-600 px-2 py-0.5 rounded-md text-flight-100">{pilot.rank}</span>
                                  </h3>
                                  <p className="text-sm text-slate-400">License: {pilot.license_no}</p>
                                </div>
                              </div>

                              <div className="flex items-center gap-6">
                                <div>
                                  <p className="text-xs text-slate-400 mb-1">Risk Score</p>
                                  <div className="flex items-center gap-2">
                                    <div className="font-bold text-2xl text-emerald-400">{pilot.risk_score}</div>
                                    <div className="text-xs font-bold text-emerald-400 bg-emerald-400/10 px-2 py-0.5 rounded">{pilot.risk_category}</div>
                                  </div>
                                </div>

                                {pilot.dgca_recommendations && pilot.dgca_recommendations.length > 0 && (
                                  <div>
                                    <p className="text-xs text-slate-400 mb-1">DGCA Status</p>
                                    <p className="text-sm font-medium text-emerald-400 flex items-center gap-1">
                                      <CheckCircle2 size={14} /> Compliant
                                    </p>
                                  </div>
                                )}
                              </div>
                            </div>

                            {/* Langchain Groq Justification Box */}
                            <div className="flex-1 bg-flight-800/80 p-4 rounded-lg border border-flight-700 relative">
                              <div className="absolute top-0 right-0 p-2">
                                <FileText size={16} className="text-slate-500" />
                              </div>
                              <p className="text-xs font-bold text-flight-400 uppercase tracking-widest mb-2 flex items-center gap-2">
                                <Bot size={14} /> AI Justification
                              </p>
                              <p className="text-sm text-slate-300 leading-relaxed italic">
                                "{pilot.justification}"
                              </p>
                            </div>
                          </div>

                          {/* Approval / Reject Buttons */}
                          <div className="mt-6 pt-4 border-t border-flight-800 flex justify-end gap-3 z-10 relative">
                            {pilot.status && <span className="mr-auto text-sm text-slate-400 self-center">{pilot.status}</span>}

                            <button
                              onClick={() => handleAction(pilot.pilot_id, msg.data.flightId, pilot.justification, 'reject', msg.id)}
                              disabled={!!pilot.action_taken}
                              className="px-6 py-2 rounded-lg font-bold text-sm bg-flight-800 text-rose-400 border border-flight-700 hover:bg-rose-500/10 hover:border-rose-500/30 transition shadow-inner disabled:opacity-50"
                            >
                              Reject
                            </button>
                            <button
                              onClick={() => handleAction(pilot.pilot_id, msg.data.flightId, pilot.justification, 'accept', msg.id)}
                              disabled={!!pilot.action_taken}
                              className="px-8 py-2 rounded-lg font-bold text-sm bg-blue-600 text-white hover:bg-blue-500 transition shadow-[0_0_15px_rgba(37,99,235,0.4)] disabled:opacity-50"
                            >
                              Approve Delivery
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                </div>
              )}
            </div>

            {msg.role === 'user' && (
              <div className="w-10 h-10 rounded-full bg-slate-700 flex items-center justify-center shrink-0">
                <User size={20} className="text-slate-300" />
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="flex gap-4">
            <div className="w-10 h-10 rounded-full bg-flight-600 flex items-center justify-center">
              <div className="w-5 h-5 border-2 border-white/20 border-t-white rounded-full animate-spin"></div>
            </div>
            <div className="glass-panel max-w-[85%] rounded-2xl px-6 py-4 flex items-center gap-3">
              <span className="text-flight-400 font-medium">Analyzing pilot availability</span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Bar */}
      <div className="p-6 pt-2 bg-gradient-to-t from-flight-900 via-flight-900 pb-10">
        <div className="relative max-w-4xl mx-auto shadow-2xl rounded-2xl">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            placeholder='Try "Find pilots for flight 1" or "Who flew more than 40 hours?"'
            className="w-full bg-flight-800/80 border-2 border-flight-600 text-white font-medium pl-6 pr-14 py-4 rounded-2xl focus:outline-none focus:border-flight-400 focus:bg-flight-800 transition-colors placeholder:text-slate-500 shadow-inner"
          />
          <button
            onClick={handleSend}
            disabled={loading || !input.trim()}
            className="absolute right-3 top-1/2 -translate-y-1/2 bg-flight-500 hover:bg-flight-400 text-white p-2 rounded-xl transition-all disabled:opacity-50 disabled:hover:bg-flight-500"
          >
            <Send size={20} />
          </button>
        </div>
      </div>
    </div>
  );
}

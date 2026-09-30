import React, { useState } from 'react';
import { Send, Sparkles, CheckCircle2, AlertCircle, Play, Image as ImageIcon } from 'lucide-react';

interface Citation {
  moment_id?: string;
  t_start: number;
  t_end: number;
  timestamp_str: string;
  type: string;
  thumbnail?: string;
  transcript?: string;
  caption?: string;
  ocr?: string[];
}

interface Message {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  citations?: Citation[];
  confidence?: number;
  intent?: string;
}

interface ChatPanelProps {
  videoId: string;
  onSeek: (time: number) => void;
}

export const ChatPanel: React.FC<ChatPanelProps> = ({ videoId, onSeek }) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      sender: 'assistant',
      text: 'Ask me anything about this video! I reason across speech transcripts, visual slides, and scene actions, giving exact timestamp citations for every claim.',
    },
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const sampleQuestions = [
    'Summarize this video',
    'What was shown on the slides?',
    'What did the speaker say in the beginning?',
  ];

  const handleSend = async (questionText?: string) => {
    const q = questionText || input;
    if (!q.trim() || isLoading) return;

    const userMsg: Message = {
      id: Date.now().toString(),
      sender: 'user',
      text: q,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setIsLoading(true);

    try {
      const resp = await fetch(`/videos/${videoId}/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q }),
      });

      if (!resp.ok) {
        throw new Error(`Server returned ${resp.status}`);
      }

      const data = await resp.json();
      const botMsg: Message = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        text: data.answer,
        citations: data.citations || [],
        confidence: data.confidence,
        intent: data.intent,
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          sender: 'assistant',
          text: `Sorry, an error occurred while reasoning: ${err.message}`,
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-900 rounded-xl border border-slate-800 overflow-hidden">
      {/* Header */}
      <div className="p-3 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Sparkles className="w-4 h-4 text-indigo-400" />
          <h3 className="text-sm font-semibold text-slate-200">Agentic Multimodal Q&A</h3>
        </div>
        <span className="text-[11px] px-2 py-0.5 rounded-full bg-indigo-950 text-indigo-300 border border-indigo-800/60">
          Grounded Citations
        </span>
      </div>

      {/* Message List */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex flex-col ${m.sender === 'user' ? 'items-end' : 'items-start'}`}
          >
            <div
              className={`max-w-[88%] rounded-xl p-3 text-xs leading-relaxed ${
                m.sender === 'user'
                  ? 'bg-indigo-600 text-white rounded-br-xs'
                  : 'bg-slate-800/80 text-slate-200 border border-slate-700/60 rounded-bl-xs'
              }`}
            >
              <p>{m.text}</p>

              {/* Citations list */}
              {m.citations && m.citations.length > 0 && (
                <div className="mt-3 pt-2.5 border-t border-slate-700/60 space-y-2">
                  <div className="flex items-center justify-between text-[11px] text-slate-400">
                    <span className="font-semibold text-slate-300">Evidence Citations:</span>
                    {m.confidence !== undefined && (
                      <span className="flex items-center space-x-1 text-emerald-400">
                        <CheckCircle2 className="w-3 h-3" />
                        <span>{(m.confidence * 100).toFixed(0)}% confidence</span>
                      </span>
                    )}
                  </div>

                  <div className="grid grid-cols-1 gap-2">
                    {m.citations.map((c, i) => (
                      <div
                        key={i}
                        onClick={() => onSeek(c.t_start)}
                        className="flex items-center justify-between p-2 rounded bg-slate-900/80 hover:bg-slate-700/50 border border-slate-700/40 cursor-pointer transition-colors group"
                      >
                        <div className="flex items-center space-x-2">
                          <button className="p-1 rounded bg-indigo-600/30 text-indigo-400 group-hover:bg-indigo-600 group-hover:text-white transition-colors">
                            <Play className="w-2.5 h-2.5 fill-current" />
                          </button>
                          <div>
                            <span className="font-mono text-[11px] text-indigo-400 font-medium">
                              {c.timestamp_str}
                            </span>
                            <span className="text-[10px] text-slate-400 ml-2 font-mono">
                              ({c.type})
                            </span>
                          </div>
                        </div>

                        {c.thumbnail && (
                          <img
                            src={c.thumbnail}
                            alt="Keyframe"
                            className="w-10 h-6 object-cover rounded border border-slate-700"
                          />
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex items-center space-x-2 text-xs text-indigo-400 bg-slate-800/40 p-2.5 rounded-lg border border-slate-800 w-fit">
            <Sparkles className="w-3.5 h-3.5 animate-spin" />
            <span>Reasoning across speech, scenes, and OCR...</span>
          </div>
        )}
      </div>

      {/* Suggested Questions */}
      <div className="px-3 py-1.5 border-t border-slate-800/80 flex items-center space-x-2 overflow-x-auto text-[11px]">
        <span className="text-slate-500 whitespace-nowrap">Try:</span>
        {sampleQuestions.map((sq, i) => (
          <button
            key={i}
            onClick={() => handleSend(sq)}
            className="px-2 py-0.5 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-slate-200 whitespace-nowrap transition-colors border border-slate-700/50"
          >
            {sq}
          </button>
        ))}
      </div>

      {/* Input Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="p-3 border-t border-slate-800 flex items-center space-x-2"
      >
        <input
          type="text"
          placeholder="Ask a question about speech, visuals, or slides..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={isLoading}
          className="flex-1 bg-slate-800 text-xs rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:ring-1 focus:ring-indigo-500 placeholder-slate-500"
        />
        <button
          type="submit"
          disabled={!input.trim() || isLoading}
          className="p-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white transition-colors"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
};

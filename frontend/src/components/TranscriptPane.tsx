import React, { useState, useRef, useEffect } from 'react';
import { Search, User } from 'lucide-react';

interface TranscriptSegment {
  moment_id: string;
  t_start: number;
  t_end: number;
  text: string;
  speakers: string[];
}

interface TranscriptPaneProps {
  segments: TranscriptSegment[];
  currentTime: number;
  onSeek: (time: number) => void;
}

export const TranscriptPane: React.FC<TranscriptPaneProps> = ({
  segments,
  currentTime,
  onSeek,
}) => {
  const [filter, setFilter] = useState('');
  const activeRef = useRef<HTMLDivElement>(null);

  const filteredSegments = segments.filter((s) =>
    s.text.toLowerCase().includes(filter.toLowerCase())
  );

  return (
    <div className="flex flex-col h-full bg-slate-900 rounded-xl border border-slate-800 overflow-hidden">
      {/* Header */}
      <div className="p-3 border-b border-slate-800 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-200">Synchronized Transcript</h3>
        <div className="relative w-48">
          <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-slate-500" />
          <input
            type="text"
            placeholder="Search transcript..."
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="w-full bg-slate-800 text-xs rounded-lg pl-8 pr-3 py-1.5 text-slate-200 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>
      </div>

      {/* Segments List */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
        {filteredSegments.length === 0 ? (
          <div className="text-center text-xs text-slate-500 py-8">
            No speech transcript segments found.
          </div>
        ) : (
          filteredSegments.map((seg) => {
            const isActive = currentTime >= seg.t_start && currentTime <= seg.t_end;
            const speaker = seg.speakers[0] || 'SPEAKER_00';
            const isSpeaker1 = speaker.includes('01');

            return (
              <div
                key={seg.moment_id}
                ref={isActive ? activeRef : null}
                onClick={() => onSeek(seg.t_start)}
                className={`p-2.5 rounded-lg cursor-pointer transition-all border ${
                  isActive
                    ? 'bg-indigo-950/60 border-indigo-500/80 shadow-md ring-1 ring-indigo-500/40'
                    : 'bg-slate-800/40 border-slate-800 hover:bg-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between text-xs mb-1">
                  <span
                    className={`inline-flex items-center space-x-1 px-1.5 py-0.5 rounded text-[10px] font-medium ${
                      isSpeaker1
                        ? 'bg-emerald-950/80 text-emerald-400 border border-emerald-800/50'
                        : 'bg-indigo-950/80 text-indigo-400 border border-indigo-800/50'
                    }`}
                  >
                    <User className="w-2.5 h-2.5" />
                    <span>{speaker}</span>
                  </span>
                  <span className="font-mono text-[11px] text-slate-400">
                    {formatTime(seg.t_start)}
                  </span>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">{seg.text}</p>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

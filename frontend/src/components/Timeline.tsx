import React from 'react';

interface Chapter {
  id: string;
  index: number;
  t_start: number;
  t_end: number;
  title: string;
  summary: string;
}

interface Highlight {
  id: string;
  t_start: number;
  t_end: number;
  score: number;
  reason: string;
}

interface TimelineProps {
  duration: number;
  currentTime: number;
  chapters: Chapter[];
  highlights: Highlight[];
  onSeek: (time: number) => void;
}

export const Timeline: React.FC<TimelineProps> = ({
  duration,
  currentTime,
  chapters,
  highlights,
  onSeek,
}) => {
  const progressBarRef = React.useRef<HTMLDivElement>(null);

  const handleClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!progressBarRef.current || duration <= 0) return;
    const rect = progressBarRef.current.getBoundingClientRect();
    const clickX = e.clientX - rect.left;
    const pct = Math.max(0, Math.min(1, clickX / rect.width));
    onSeek(pct * duration);
  };

  const progressPct = duration > 0 ? (currentTime / duration) * 100 : 0;

  return (
    <div className="w-full bg-slate-900/90 rounded-xl p-3 border border-slate-800 space-y-2">
      <div className="flex items-center justify-between text-xs text-slate-400 font-mono">
        <span>{formatTime(currentTime)}</span>
        <span className="text-slate-500">Interactive Multimodal Timeline</span>
        <span>{formatTime(duration)}</span>
      </div>

      {/* Main Timeline Bar */}
      <div
        ref={progressBarRef}
        onClick={handleClick}
        className="relative h-6 bg-slate-800 rounded-lg cursor-pointer overflow-hidden border border-slate-700/60 select-none group"
      >
        {/* Chapter Blocks Background */}
        {chapters.map((chap) => {
          if (duration <= 0) return null;
          const left = (chap.t_start / duration) * 100;
          const width = Math.max(1, ((chap.t_end - chap.t_start) / duration) * 100);
          return (
            <div
              key={chap.id}
              style={{ left: `${left}%`, width: `${width}%` }}
              title={`Chapter: ${chap.title} (${formatTime(chap.t_start)} - ${formatTime(chap.t_end)})`}
              className="absolute top-0 bottom-0 border-r border-slate-600/40 bg-slate-700/30 hover:bg-slate-600/50 transition-colors"
            />
          );
        })}

        {/* Progress Fill */}
        <div
          style={{ width: `${progressPct}%` }}
          className="absolute top-0 bottom-0 left-0 bg-indigo-600/60 transition-all pointer-events-none"
        />

        {/* Highlight Markers */}
        {highlights.map((h) => {
          if (duration <= 0) return null;
          const left = (h.t_start / duration) * 100;
          return (
            <div
              key={h.id}
              style={{ left: `${left}%` }}
              title={`Highlight: ${h.reason}`}
              className="absolute top-1 bottom-1 w-1 bg-amber-400 rounded-full z-10 hover:scale-150 transition-transform"
            />
          );
        })}

        {/* Playhead Pin */}
        <div
          style={{ left: `${progressPct}%` }}
          className="absolute top-0 bottom-0 w-0.5 bg-white shadow-lg z-20 pointer-events-none"
        />
      </div>

      {/* Chapters Legend */}
      {chapters.length > 0 && (
        <div className="flex items-center space-x-2 overflow-x-auto py-1 text-xs">
          {chapters.map((c) => (
            <button
              key={c.id}
              onClick={() => onSeek(c.t_start)}
              className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white whitespace-nowrap transition-colors border border-slate-700/50"
            >
              <span className="font-mono text-indigo-400 mr-1.5">{formatTime(c.t_start)}</span>
              {c.title}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

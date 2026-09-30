import React, { useState } from 'react';
import { Bookmark, Star, Scissors, Download, Play } from 'lucide-react';

interface Chapter {
  id: string;
  index: number;
  t_start: number;
  t_end: number;
  title: string;
  summary: string;
  thumbnail?: string;
}

interface Highlight {
  id: string;
  t_start: number;
  t_end: number;
  score: number;
  reason: string;
  clip_url?: string;
}

interface HighlightsPaneProps {
  videoId: string;
  chapters: Chapter[];
  highlights: Highlight[];
  onSeek: (time: number) => void;
}

export const HighlightsPane: React.FC<HighlightsPaneProps> = ({
  videoId,
  chapters,
  highlights,
  onSeek,
}) => {
  const [activeTab, setActiveTab] = useState<'chapters' | 'highlights' | 'clipper'>('chapters');
  const [clipStart, setClipStart] = useState('0');
  const [clipEnd, setClipEnd] = useState('10');
  const [isClipping, setIsClipping] = useState(false);
  const [generatedClipUrl, setGeneratedClipUrl] = useState<string | null>(null);

  const handleExportClip = async () => {
    const s = parseFloat(clipStart);
    const e = parseFloat(clipEnd);
    if (isNaN(s) || isNaN(e) || s >= e) {
      alert('Please enter valid start and end times (start < end).');
      return;
    }

    setIsClipping(true);
    setGeneratedClipUrl(null);
    try {
      const resp = await fetch(`/videos/${videoId}/clip`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ start_sec: s, end_sec: e }),
      });
      if (resp.ok) {
        const data = await resp.json();
        setGeneratedClipUrl(data.clip_url);
      }
    } catch (err) {
      console.error('Clip generation error:', err);
    } finally {
      setIsClipping(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-900 rounded-xl border border-slate-800 overflow-hidden">
      {/* Tabs */}
      <div className="flex border-b border-slate-800 text-xs font-medium">
        <button
          onClick={() => setActiveTab('chapters')}
          className={`flex-1 py-3 flex items-center justify-center space-x-1.5 transition-colors border-b-2 ${
            activeTab === 'chapters'
              ? 'border-indigo-500 text-indigo-400 bg-slate-800/50'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Bookmark className="w-3.5 h-3.5" />
          <span>Chapters ({chapters.length})</span>
        </button>
        <button
          onClick={() => setActiveTab('highlights')}
          className={`flex-1 py-3 flex items-center justify-center space-x-1.5 transition-colors border-b-2 ${
            activeTab === 'highlights'
              ? 'border-indigo-500 text-indigo-400 bg-slate-800/50'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Star className="w-3.5 h-3.5" />
          <span>Highlights ({highlights.length})</span>
        </button>
        <button
          onClick={() => setActiveTab('clipper')}
          className={`flex-1 py-3 flex items-center justify-center space-x-1.5 transition-colors border-b-2 ${
            activeTab === 'clipper'
              ? 'border-indigo-500 text-indigo-400 bg-slate-800/50'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Scissors className="w-3.5 h-3.5" />
          <span>Clip Export</span>
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {/* Chapters Tab */}
        {activeTab === 'chapters' && (
          <div className="space-y-2.5">
            {chapters.length === 0 ? (
              <div className="text-center text-xs text-slate-500 py-8">
                No chapters generated yet.
              </div>
            ) : (
              chapters.map((c) => (
                <div
                  key={c.id}
                  onClick={() => onSeek(c.t_start)}
                  className="p-3 rounded-lg bg-slate-800/40 hover:bg-slate-800 border border-slate-700/50 cursor-pointer transition-colors"
                >
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-semibold text-slate-200">{c.title}</span>
                    <span className="font-mono text-[11px] text-indigo-400">
                      {formatTime(c.t_start)} - {formatTime(c.t_end)}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                    {c.summary}
                  </p>
                </div>
              ))
            )}
          </div>
        )}

        {/* Highlights Tab */}
        {activeTab === 'highlights' && (
          <div className="space-y-2.5">
            {highlights.length === 0 ? (
              <div className="text-center text-xs text-slate-500 py-8">
                No highlights detected yet.
              </div>
            ) : (
              highlights.map((h) => (
                <div
                  key={h.id}
                  className="p-3 rounded-lg bg-slate-800/40 border border-slate-700/50 space-y-2"
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-mono text-indigo-400 font-medium">
                      {formatTime(h.t_start)} - {formatTime(h.t_end)}
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-amber-950/80 text-amber-400 border border-amber-800/50 text-[10px] font-semibold">
                      {(h.score * 100).toFixed(0)}% Interest
                    </span>
                  </div>

                  <p className="text-xs text-slate-300">{h.reason}</p>

                  <div className="flex items-center space-x-2 pt-1">
                    <button
                      onClick={() => onSeek(h.t_start)}
                      className="px-2.5 py-1 rounded bg-indigo-600/30 hover:bg-indigo-600 text-indigo-300 hover:text-white text-xs flex items-center space-x-1 transition-colors"
                    >
                      <Play className="w-3 h-3 fill-current" />
                      <span>Play Highlight</span>
                    </button>
                    {h.clip_url && (
                      <a
                        href={h.clip_url}
                        download
                        className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white text-xs flex items-center space-x-1 transition-colors border border-slate-700"
                      >
                        <Download className="w-3 h-3" />
                        <span>Download MP4</span>
                      </a>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {/* Clipper Tab */}
        {activeTab === 'clipper' && (
          <div className="p-2 space-y-4 text-xs">
            <p className="text-slate-400">
              Export high-resolution subclips for social sharing, presentations, or documentation.
            </p>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Start Time (sec):</label>
                <input
                  type="number"
                  step="0.5"
                  value={clipStart}
                  onChange={(e) => setClipStart(e.target.value)}
                  className="w-full bg-slate-800 border border-slate-700 rounded-lg p-2 text-slate-200 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                />
              </div>
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">End Time (sec):</label>
                <input
                  type="number"
                  step="0.5"
                  value={clipEnd}
                  onChange={(e) => setClipEnd(e.target.value)}
                  className="w-full bg-slate-800 border border-slate-700 rounded-lg p-2 text-slate-200 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                />
              </div>
            </div>

            <button
              onClick={handleExportClip}
              disabled={isClipping}
              className="w-full py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg font-medium transition-colors flex items-center justify-center space-x-2"
            >
              <Scissors className="w-3.5 h-3.5" />
              <span>{isClipping ? 'Generating MP4 Clip...' : 'Extract Video Clip'}</span>
            </button>

            {generatedClipUrl && (
              <div className="p-3 bg-emerald-950/40 border border-emerald-800/60 rounded-lg space-y-2">
                <span className="text-emerald-400 font-semibold block">Clip Ready!</span>
                <video src={generatedClipUrl} controls className="w-full rounded border border-emerald-900" />
                <a
                  href={generatedClipUrl}
                  download="clip.mp4"
                  className="inline-flex items-center space-x-1.5 text-xs text-emerald-300 hover:text-white"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download MP4 File</span>
                </a>
              </div>
            )}
          </div>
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

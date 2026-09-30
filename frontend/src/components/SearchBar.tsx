import React, { useState } from 'react';
import { Search, Play, Layers } from 'lucide-react';

interface MomentHit {
  moment_id: string;
  video_id: string;
  t_start: number;
  t_end: number;
  score: number;
  modalities: string[];
  transcript: string;
  caption: string;
  ocr: string[];
  thumbnail_url?: string;
}

interface SearchBarProps {
  videoId?: string;
  onSeek: (time: number) => void;
}

export const SearchBar: React.FC<SearchBarProps> = ({ videoId, onSeek }) => {
  const [query, setQuery] = useState('');
  const [hits, setHits] = useState<MomentHit[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [showResults, setShowResults] = useState(false);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    setIsSearching(true);
    setShowResults(true);
    try {
      const resp = await fetch('/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, video_id: videoId, top_k: 8 }),
      });
      if (resp.ok) {
        const data = await resp.json();
        setHits(data.hits || []);
      }
    } catch (err) {
      console.error('Search failed:', err);
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="relative w-full max-w-2xl">
      <form onSubmit={handleSearch} className="relative">
        <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
        <input
          type="text"
          placeholder="Semantic video search (e.g., 'chart with revenue', 'dog in pool', 'red car')..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="w-full bg-slate-900 border border-slate-700/80 rounded-xl pl-9 pr-24 py-2.5 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500 shadow-lg"
        />
        <button
          type="submit"
          disabled={isSearching || !query.trim()}
          className="absolute right-1.5 top-1.5 bottom-1.5 px-3 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-xs font-medium transition-colors"
        >
          {isSearching ? 'Searching...' : 'Search'}
        </button>
      </form>

      {/* Results Dropdown */}
      {showResults && (
        <div className="absolute top-full mt-2 left-0 right-0 bg-slate-900 border border-slate-700 rounded-xl shadow-2xl p-3 z-50 max-h-96 overflow-y-auto space-y-2">
          <div className="flex items-center justify-between pb-2 border-b border-slate-800 text-xs text-slate-400">
            <span>Found {hits.length} matching moments</span>
            <button
              onClick={() => setShowResults(false)}
              className="text-slate-500 hover:text-slate-300"
            >
              Close
            </button>
          </div>

          {hits.length === 0 && !isSearching && (
            <div className="text-center py-6 text-xs text-slate-500">
              No matching moments found for this query.
            </div>
          )}

          {hits.map((hit) => {
            const timeStr = `${formatTime(hit.t_start)} - ${formatTime(hit.t_end)}`;
            const snippet = hit.transcript || hit.caption || hit.ocr.join(', ');

            return (
              <div
                key={hit.moment_id}
                onClick={() => {
                  onSeek(hit.t_start);
                  setShowResults(false);
                }}
                className="flex items-start space-x-3 p-2 rounded-lg bg-slate-800/40 hover:bg-slate-800 cursor-pointer border border-slate-700/40 transition-colors group"
              >
                {hit.thumbnail_url ? (
                  <img
                    src={hit.thumbnail_url}
                    alt="Thumbnail"
                    className="w-20 h-12 object-cover rounded bg-black shrink-0 border border-slate-700"
                  />
                ) : (
                  <div className="w-20 h-12 rounded bg-slate-800 flex items-center justify-center shrink-0 border border-slate-700">
                    <Play className="w-4 h-4 text-slate-500 group-hover:text-indigo-400" />
                  </div>
                )}

                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-mono text-indigo-400 font-medium">{timeStr}</span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-700/60 text-slate-300">
                      Score: {(hit.score * 100).toFixed(0)}%
                    </span>
                  </div>
                  <p className="text-xs text-slate-300 line-clamp-2 leading-relaxed">
                    {snippet}
                  </p>
                  <div className="mt-1 flex items-center space-x-1.5 text-[10px] text-slate-500">
                    <Layers className="w-2.5 h-2.5" />
                    <span>Matched via: {hit.modalities.join(', ')}</span>
                  </div>
                </div>
              </div>
            );
          })}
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

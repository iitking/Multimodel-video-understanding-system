import React, { useState, useEffect } from 'react';
import { VideoPlayer } from './components/VideoPlayer';
import { Timeline } from './components/Timeline';
import { TranscriptPane } from './components/TranscriptPane';
import { ChatPanel } from './components/ChatPanel';
import { SearchBar } from './components/SearchBar';
import { HighlightsPane } from './components/HighlightsPane';
import { VideoUploadModal } from './components/VideoUploadModal';
import { Video, Film, Sparkles, Upload, PlayCircle, Layers } from 'lucide-react';

interface VideoItem {
  id: string;
  title: string;
  filename: string;
  duration: number;
  fps: number;
  status: string;
  progress_pct: number;
  current_stage: string;
  summary_short?: string;
  summary?: string;
}

export const App: React.FC = () => {
  const [videos, setVideos] = useState<VideoItem[]>([]);
  const [selectedVideoId, setSelectedVideoId] = useState<string | null>(null);
  const [videoDetails, setVideoDetails] = useState<any>(null);
  const [transcript, setTranscript] = useState<any[]>([]);
  const [highlights, setHighlights] = useState<any[]>([]);

  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [seekTime, setSeekTime] = useState<number | null>(null);

  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [rightPanelTab, setRightPanelTab] = useState<'chat' | 'highlights'>('chat');

  const fetchVideos = async () => {
    try {
      const resp = await fetch('/videos');
      if (resp.ok) {
        const data = await resp.json();
        setVideos(data);
        if (data.length > 0 && !selectedVideoId) {
          setSelectedVideoId(data[0].id);
        }
      }
    } catch (err) {
      console.error('Failed to fetch videos:', err);
    }
  };

  useEffect(() => {
    fetchVideos();
  }, []);

  useEffect(() => {
    if (!selectedVideoId) return;

    // Fetch video details
    fetch(`/videos/${selectedVideoId}`)
      .then((r) => r.json())
      .then((data) => {
        setVideoDetails(data);
        if (data.duration) setDuration(data.duration);
      })
      .catch(console.error);

    // Fetch transcript
    fetch(`/videos/${selectedVideoId}/transcript`)
      .then((r) => r.json())
      .then((data) => setTranscript(data.segments || []))
      .catch(console.error);

    // Fetch highlights
    fetch(`/videos/${selectedVideoId}/highlights`)
      .then((r) => r.json())
      .then((data) => setHighlights(data.highlights || []))
      .catch(console.error);
  }, [selectedVideoId]);

  const handleSeek = (time: number) => {
    setCurrentTime(time);
    setSeekTime(time);
  };

  return (
    <div className="min-h-screen bg-[#0B0F17] text-slate-100 flex flex-col font-sans">
      {/* Top Navbar */}
      <header className="h-16 border-b border-slate-800 bg-slate-900/60 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-40">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-600 text-white shadow-lg shadow-indigo-500/20">
            <Film className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-white flex items-center space-x-2">
              <span>MULTIMODAL VIDEO UNDERSTANDING</span>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-indigo-950 text-indigo-400 border border-indigo-800/80">
                v1.0
              </span>
            </h1>
            <p className="text-[11px] text-slate-400">Agentic Multimodal Reasoning & Temporal QA</p>
          </div>
        </div>

        {/* Global Search Bar */}
        <div className="flex-1 max-w-xl mx-8">
          <SearchBar videoId={selectedVideoId || undefined} onSeek={handleSeek} />
        </div>

        {/* Video Selector & Upload */}
        <div className="flex items-center space-x-3">
          {videos.length > 0 && (
            <select
              value={selectedVideoId || ''}
              onChange={(e) => setSelectedVideoId(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-xs rounded-xl px-3 py-2 text-slate-200 focus:outline-none focus:ring-1 focus:ring-indigo-500 max-w-xs truncate"
            >
              {videos.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.title} ({v.duration > 0 ? `${v.duration.toFixed(0)}s` : v.status})
                </option>
              ))}
            </select>
          )}

          <button
            onClick={() => setIsUploadOpen(true)}
            className="flex items-center space-x-2 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium shadow-lg shadow-indigo-600/30 transition-all hover:scale-105 active:scale-95"
          >
            <Upload className="w-3.5 h-3.5" />
            <span>Upload Video</span>
          </button>
        </div>
      </header>

      {/* Main Workspace */}
      <main className="flex-1 p-6 grid grid-cols-12 gap-6 overflow-hidden">
        {/* Left Column: Player, Timeline, Transcript */}
        <div className="col-span-12 lg:col-span-8 flex flex-col space-y-4 h-full">
          {selectedVideoId ? (
            <>
              {/* Video Player */}
              <VideoPlayer
                src={`/videos/${selectedVideoId}/stream`}
                currentTime={currentTime}
                onTimeUpdate={setCurrentTime}
                onDurationChange={setDuration}
                seekTime={seekTime}
              />

              {/* Interactive Timeline */}
              <Timeline
                duration={duration}
                currentTime={currentTime}
                chapters={videoDetails?.chapters || []}
                highlights={highlights}
                onSeek={handleSeek}
              />

              {/* Synchronized Transcript */}
              <div className="h-64">
                <TranscriptPane
                  segments={transcript}
                  currentTime={currentTime}
                  onSeek={handleSeek}
                />
              </div>
            </>
          ) : (
            <div className="h-full flex flex-col items-center justify-center border-2 border-dashed border-slate-800 rounded-2xl p-12 text-center bg-slate-900/30">
              <PlayCircle className="w-12 h-12 text-slate-600 mb-4" />
              <h3 className="text-base font-semibold text-slate-300 mb-1">
                No Video Selected
              </h3>
              <p className="text-xs text-slate-500 max-w-md mb-6">
                Upload a video file or direct URL to extract speech, detect scenes, OCR slides, and ask agentic questions.
              </p>
              <button
                onClick={() => setIsUploadOpen(true)}
                className="px-4 py-2 bg-indigo-600 text-white rounded-xl text-xs font-medium hover:bg-indigo-500 shadow-lg shadow-indigo-600/30"
              >
                Upload Video Now
              </button>
            </div>
          )}
        </div>

        {/* Right Column: Q&A Chat & Highlights Drawer */}
        <div className="col-span-12 lg:col-span-4 flex flex-col h-full space-y-3">
          {/* View Toggle */}
          <div className="flex bg-slate-900 p-1 rounded-xl border border-slate-800 text-xs">
            <button
              onClick={() => setRightPanelTab('chat')}
              className={`flex-1 py-1.5 rounded-lg font-medium transition-all flex items-center justify-center space-x-1.5 ${
                rightPanelTab === 'chat'
                  ? 'bg-indigo-600 text-white shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Agentic Chat</span>
            </button>
            <button
              onClick={() => setRightPanelTab('highlights')}
              className={`flex-1 py-1.5 rounded-lg font-medium transition-all flex items-center justify-center space-x-1.5 ${
                rightPanelTab === 'highlights'
                  ? 'bg-indigo-600 text-white shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <Layers className="w-3.5 h-3.5" />
              <span>Chapters & Highlights</span>
            </button>
          </div>

          {/* Panel Views */}
          <div className="flex-1 min-h-[500px]">
            {selectedVideoId ? (
              rightPanelTab === 'chat' ? (
                <ChatPanel videoId={selectedVideoId} onSeek={handleSeek} />
              ) : (
                <HighlightsPane
                  videoId={selectedVideoId}
                  chapters={videoDetails?.chapters || []}
                  highlights={highlights}
                  onSeek={handleSeek}
                />
              )
            ) : (
              <div className="h-full bg-slate-900 rounded-xl border border-slate-800 flex items-center justify-center text-xs text-slate-500">
                Select or upload a video to activate multimodal tools.
              </div>
            )}
          </div>
        </div>
      </main>

      {/* Upload Modal */}
      <VideoUploadModal
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
        onVideoUploaded={(newId) => {
          fetchVideos();
          setSelectedVideoId(newId);
        }}
      />
    </div>
  );
};

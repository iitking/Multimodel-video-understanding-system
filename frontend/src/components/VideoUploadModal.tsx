import React, { useState, useEffect } from 'react';
import { X, Upload, Link, CheckCircle, AlertCircle, Loader2 } from 'lucide-react';

interface VideoUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onVideoUploaded: (videoId: string) => void;
}

export const VideoUploadModal: React.FC<VideoUploadModalProps> = ({
  isOpen,
  onClose,
  onVideoUploaded,
}) => {
  const [tab, setTab] = useState<'file' | 'url'>('file');
  const [file, setFile] = useState<File | null>(null);
  const [url, setUrl] = useState('');
  const [title, setTitle] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [activeVideoId, setActiveVideoId] = useState<string | null>(null);
  const [status, setStatus] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  // Poll status when video is processing
  useEffect(() => {
    if (!activeVideoId) return;

    const interval = setInterval(async () => {
      try {
        const resp = await fetch(`/videos/${activeVideoId}/status`);
        if (resp.ok) {
          const data = await resp.json();
          setStatus(data);
          if (data.status === 'ready') {
            clearInterval(interval);
            setTimeout(() => {
              onVideoUploaded(activeVideoId);
              onClose();
            }, 800);
          } else if (data.status === 'failed') {
            setError(data.error_message || 'Processing failed');
            clearInterval(interval);
          }
        }
      } catch (err) {
        console.error('Status poll error:', err);
      }
    }, 1500);

    return () => clearInterval(interval);
  }, [activeVideoId, onVideoUploaded, onClose]);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const formData = new FormData();
      if (title.trim()) formData.append('title', title.trim());

      if (tab === 'file') {
        if (!file) throw new Error('Please select a video file.');
        formData.append('file', file);
      } else {
        if (!url.trim()) throw new Error('Please enter a video URL.');
        formData.append('url', url.trim());
      }

      const resp = await fetch('/videos', {
        method: 'POST',
        body: formData,
      });

      if (!resp.ok) {
        const errData = await resp.json().catch(() => ({}));
        throw new Error(errData.detail || `Upload failed with HTTP ${resp.status}`);
      }

      const data = await resp.json();
      setActiveVideoId(data.id);
    } catch (err: any) {
      setError(err.message);
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-lg overflow-hidden shadow-2xl">
        {/* Header */}
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-white">Ingest New Video</h2>
          <button
            onClick={onClose}
            disabled={isSubmitting && status?.status !== 'ready'}
            className="text-slate-400 hover:text-white disabled:opacity-30"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Status / In Progress View */}
        {activeVideoId ? (
          <div className="p-6 space-y-4 text-center">
            <Loader2 className="w-10 h-10 text-indigo-500 animate-spin mx-auto" />
            <h3 className="text-base font-semibold text-white">
              Processing Video Pipeline
            </h3>
            <p className="text-xs text-slate-400">
              Stage: <span className="font-semibold text-indigo-400">{status?.stage || 'Initializing'}</span> ({status?.progress_pct || 10}%)
            </p>

            {/* Progress Bar */}
            <div className="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
              <div
                className="bg-indigo-600 h-2.5 rounded-full transition-all duration-500"
                style={{ width: `${status?.progress_pct || 10}%` }}
              />
            </div>

            <div className="text-[11px] text-slate-500 space-y-1 text-left bg-slate-800/40 p-3 rounded-lg border border-slate-800">
              <div>✓ Ingestion & Probing</div>
              <div>✓ Audio Extraction (16kHz PCM)</div>
              <div>✓ Scene & Shot Segmentation</div>
              <div>✓ Whisper Speech Transcription</div>
              <div>✓ Keyframe VLM Captioning & OCR</div>
              <div>✓ Multi-modal Indexing & RRF Setup</div>
            </div>

            {error && (
              <div className="p-3 bg-red-950/60 border border-red-800 text-red-300 text-xs rounded-lg flex items-center space-x-2 text-left">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="p-5 space-y-4">
            {/* Tabs */}
            <div className="flex bg-slate-800 p-1 rounded-xl text-xs">
              <button
                type="button"
                onClick={() => setTab('file')}
                className={`flex-1 py-1.5 rounded-lg font-medium transition-all flex items-center justify-center space-x-1.5 ${
                  tab === 'file' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-white'
                }`}
              >
                <Upload className="w-3.5 h-3.5" />
                <span>Local File</span>
              </button>
              <button
                type="button"
                onClick={() => setTab('url')}
                className={`flex-1 py-1.5 rounded-lg font-medium transition-all flex items-center justify-center space-x-1.5 ${
                  tab === 'url' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-white'
                }`}
              >
                <Link className="w-3.5 h-3.5" />
                <span>URL Stream</span>
              </button>
            </div>

            {/* Title */}
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Video Title (Optional)
              </label>
              <input
                type="text"
                placeholder="e.g. Q3 Earnings Call or Lecture 1"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:ring-1 focus:ring-indigo-500"
              />
            </div>

            {/* Tab Inputs */}
            {tab === 'file' ? (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Choose Video File (.mp4, .mkv, .mov, .webm)
                </label>
                <input
                  type="file"
                  accept="video/*"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                  className="w-full text-xs text-slate-400 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-indigo-600 file:text-white hover:file:bg-indigo-500 bg-slate-800 rounded-xl p-2 cursor-pointer border border-slate-700"
                />
              </div>
            ) : (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Video URL
                </label>
                <input
                  type="url"
                  placeholder="https://example.com/video.mp4"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:ring-1 focus:ring-indigo-500"
                />
              </div>
            )}

            {error && (
              <div className="p-3 bg-red-950/60 border border-red-800 text-red-300 text-xs rounded-lg flex items-center space-x-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {/* Actions */}
            <div className="flex items-center justify-end space-x-2 pt-2">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 rounded-xl text-xs text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={isSubmitting}
                className="px-5 py-2 rounded-xl text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-50 transition-colors shadow-lg shadow-indigo-600/30"
              >
                {isSubmitting ? 'Starting...' : 'Ingest & Process'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};

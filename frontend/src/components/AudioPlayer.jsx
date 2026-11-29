import React, { useState, useRef, useEffect } from 'react';
import { Play, Pause, Download, Volume2, RotateCcw, FastForward } from 'lucide-react';

export default function AudioPlayer({ audioUrl, coachName, onReplay }) {
  const audioRef = useRef(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [speed, setSpeed] = useState(1.0);
  const [hasError, setHasError] = useState(false);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const handleLoadedMetadata = () => {
      setDuration(audio.duration || 0);
      setHasError(false);
    };

    const handleTimeUpdate = () => {
      setCurrentTime(audio.currentTime || 0);
    };

    const handleEnded = () => {
      setIsPlaying(false);
      setCurrentTime(0);
    };

    const handleError = (e) => {
      console.warn('[AudioPlayer] Audio playback error:', e);
      setHasError(true);
      setIsPlaying(false);
    };

    audio.addEventListener('loadedmetadata', handleLoadedMetadata);
    audio.addEventListener('timeupdate', handleTimeUpdate);
    audio.addEventListener('ended', handleEnded);
    audio.addEventListener('error', handleError);

    return () => {
      audio.removeEventListener('loadedmetadata', handleLoadedMetadata);
      audio.removeEventListener('timeupdate', handleTimeUpdate);
      audio.removeEventListener('ended', handleEnded);
      audio.removeEventListener('error', handleError);
    };
  }, [audioUrl]);

  const togglePlay = () => {
    if (!audioRef.current) return;
    if (isPlaying) {
      audioRef.current.pause();
      setIsPlaying(false);
    } else {
      audioRef.current.playbackRate = speed;
      audioRef.current.play()
        .then(() => setIsPlaying(true))
        .catch((err) => {
          console.warn('[AudioPlayer] Play failed:', err);
          setHasError(true);
        });
    }
  };

  const cycleSpeed = () => {
    const speeds = [0.75, 1.0, 1.25];
    const nextIdx = (speeds.indexOf(speed) + 1) % speeds.length;
    const nextSpeed = speeds[nextIdx];
    setSpeed(nextSpeed);
    if (audioRef.current) {
      audioRef.current.playbackRate = nextSpeed;
    }
  };

  const handleSeek = (e) => {
    const seekTo = Number(e.target.value);
    setCurrentTime(seekTo);
    if (audioRef.current) {
      audioRef.current.currentTime = seekTo;
    }
  };

  const handleDownload = () => {
    if (!audioUrl) return;
    const link = document.createElement('a');
    link.href = audioUrl;
    link.download = `${coachName || 'coach'}_voice_reply_${Date.now()}.wav`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const formatSeconds = (sec) => {
    if (!sec || isNaN(sec)) return '0:00';
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s < 10 ? '0' : ''}${s}`;
  };

  if (!audioUrl || hasError) {
    return (
      <div className="flex items-center gap-2 text-xs text-slate-400 bg-slate-900/60 border border-slate-800 rounded-lg p-2.5 mt-2">
        <Volume2 className="w-4 h-4 text-amber-500 shrink-0" />
        <span>Voice audio available in high-speed text mode</span>
      </div>
    );
  }

  return (
    <div className="mt-3 p-3 bg-gradient-to-r from-slate-900/90 to-slate-800/80 border border-amber-500/20 rounded-xl shadow-lg backdrop-blur-sm">
      <audio ref={audioRef} src={audioUrl} preload="metadata" />

      <div className="flex items-center gap-3">
        {/* Play / Pause Button */}
        <button
          onClick={togglePlay}
          className="w-10 h-10 rounded-full bg-gradient-to-tr from-amber-500 to-orange-500 hover:from-amber-400 hover:to-orange-400 text-slate-950 flex items-center justify-center shadow-md shadow-amber-500/20 transition-all transform active:scale-95 shrink-0"
          title={isPlaying ? 'Pause' : 'Play voice response'}
          aria-label={isPlaying ? 'Pause' : 'Play voice response'}
        >
          {isPlaying ? <Pause className="w-5 h-5 fill-slate-950" /> : <Play className="w-5 h-5 fill-slate-950 translate-x-0.5" />}
        </button>

        {/* Dynamic Waveform Bars */}
        <div className="flex items-center gap-1 h-6 px-1">
          <span className={`w-1 bg-amber-400/80 rounded-full transition-all ${isPlaying ? 'animate-wave-1' : 'h-2'}`} />
          <span className={`w-1 bg-amber-400/80 rounded-full transition-all ${isPlaying ? 'animate-wave-2' : 'h-4'}`} />
          <span className={`w-1 bg-amber-400/80 rounded-full transition-all ${isPlaying ? 'animate-wave-3' : 'h-5'}`} />
          <span className={`w-1 bg-amber-400/80 rounded-full transition-all ${isPlaying ? 'animate-wave-4' : 'h-3'}`} />
          <span className={`w-1 bg-amber-400/80 rounded-full transition-all ${isPlaying ? 'animate-wave-5' : 'h-2'}`} />
        </div>

        {/* Progress Scrubber and Times */}
        <div className="flex-1 flex flex-col gap-1 min-w-[120px]">
          <input
            type="range"
            min={0}
            max={duration || 100}
            value={currentTime}
            onChange={handleSeek}
            className="w-full h-1.5 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-amber-500"
          />
          <div className="flex justify-between text-[11px] font-mono text-slate-400">
            <span>{formatSeconds(currentTime)}</span>
            <span>{formatSeconds(duration)}</span>
          </div>
        </div>

        {/* Speed Toggle (0.75x, 1.0x, 1.25x) */}
        <button
          onClick={cycleSpeed}
          className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-amber-400 text-xs font-mono font-semibold border border-slate-700 hover:border-amber-500/40 transition shrink-0"
          title="Toggle playback speed"
        >
          {speed}x
        </button>

        {/* Replay */}
        {onReplay && (
          <button
            onClick={onReplay}
            className="p-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300 hover:text-amber-400 transition shrink-0"
            title="Replay cached voice"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        )}

        {/* Download Button */}
        <button
          onClick={handleDownload}
          className="p-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300 hover:text-amber-400 transition shrink-0"
          title="Download 44.1 kHz WAV Audio"
        >
          <Download className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

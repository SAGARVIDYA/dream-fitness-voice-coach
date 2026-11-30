import React, { useState, useRef, useEffect } from 'react';
import { Play, Pause, Download, Volume2, RotateCcw, AlertCircle } from 'lucide-react';

export default function AudioPlayer({ audioUrl, coachName, autoPlay = true, onReplay }) {
  const audioRef = useRef(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [speed, setSpeed] = useState(1.0);
  const [hasError, setHasError] = useState(false);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio || !audioUrl) return;

    const handleLoadedMetadata = () => {
      setDuration(audio.duration || 0);
      setHasError(false);
      if (autoPlay) {
        audio.playbackRate = speed;
        audio.play()
          .then(() => setIsPlaying(true))
          .catch((err) => {
            console.log('[AudioPlayer] Autoplay prevented by browser, click play to listen:', err.message);
            setIsPlaying(false);
          });
      }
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

    // If metadata was already loaded
    if (audio.readyState >= 1) {
      handleLoadedMetadata();
    }

    return () => {
      audio.removeEventListener('loadedmetadata', handleLoadedMetadata);
      audio.removeEventListener('timeupdate', handleTimeUpdate);
      audio.removeEventListener('ended', handleEnded);
      audio.removeEventListener('error', handleError);
    };
  }, [audioUrl, autoPlay]);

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
    const speeds = [0.85, 1.0, 1.25];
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
    link.download = `${coachName || 'coach'}_voice_${Date.now()}.wav`;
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

  const handleManualPlay = () => {
    if (!audioUrl) return;
    setHasError(false);

    // 1. Try reloading the existing audio ref
    const audio = audioRef.current;
    if (audio) {
      try {
        audio.src = audioUrl;
        audio.load();
        audio.playbackRate = speed;
        audio.play()
          .then(() => {
            setIsPlaying(true);
            setHasError(false);
          })
          .catch((err) => {
            console.warn('[AudioPlayer] Audio ref play failed, trying new Audio():', err.message);
            playWithNewAudio();
          });
        return;
      } catch (err) {
        console.warn('[AudioPlayer] Error reloading audio element:', err);
      }
    }

    playWithNewAudio();
  };

  const playWithNewAudio = () => {
    try {
      const fallbackAudio = new Audio(audioUrl);
      fallbackAudio.playbackRate = speed;
      fallbackAudio.play()
        .then(() => {
          setIsPlaying(true);
          setHasError(false);
          fallbackAudio.ontimeupdate = () => setCurrentTime(fallbackAudio.currentTime || 0);
          fallbackAudio.onended = () => {
            setIsPlaying(false);
            setCurrentTime(0);
          };
          audioRef.current = fallbackAudio;
        })
        .catch((e) => {
          console.error('[AudioPlayer] Force play fallback failed:', e.message);
          setHasError(true);
          setIsPlaying(false);
        });
    } catch (e) {
      console.error('[AudioPlayer] New Audio() creation error:', e.message);
      setHasError(true);
    }
  };

  if (!audioUrl) {
    return (
      <div className="flex items-center gap-2 text-xs text-zinc-400 bg-[#121212] border border-[#222222] rounded-lg p-2.5 mt-2">
        <Volume2 className="w-4 h-4 text-[#E10600] shrink-0" />
        <span>Text reply delivered (Voice audio cooling down)</span>
      </div>
    );
  }

  if (hasError) {
    return (
      <div className="flex items-center justify-between gap-3 text-xs text-amber-300 bg-amber-950/20 border border-amber-800/40 rounded-lg p-2.5 mt-2">
        <div className="flex items-center gap-2 min-w-0">
          <AlertCircle className="w-4 h-4 text-amber-400 shrink-0" />
          <span className="truncate">Browser blocked autoplay</span>
        </div>
        <button
          type="button"
          onClick={handleManualPlay}
          className="px-3 py-1.5 rounded-lg bg-[#E10600] hover:bg-[#FF1A1A] text-white font-semibold text-xs transition-all shadow-crimson-sm shrink-0 flex items-center gap-1.5 active:scale-95 cursor-pointer"
        >
          <span>🔊 Force Play Inside Chat</span>
        </button>
      </div>
    );
  }

  return (
    <div className="mt-3 p-3 bg-[#111111] border border-[#2A2A2A] rounded-xl shadow-lg backdrop-blur-sm">
      <audio ref={audioRef} src={audioUrl} preload="auto" />

      <div className="flex items-center gap-3">
        {/* Play / Pause Button with Crimson Glow */}
        <button
          onClick={togglePlay}
          className={`w-10 h-10 rounded-full flex items-center justify-center shadow-crimson-sm transition-all transform active:scale-95 shrink-0 ${
            isPlaying
              ? 'bg-[#E10600] text-white ring-2 ring-[#E10600]/40 animate-pulse'
              : 'bg-[#E10600] hover:bg-[#FF1A1A] text-white'
          }`}
          title={isPlaying ? 'Pause' : 'Play coach voice'}
          aria-label={isPlaying ? 'Pause' : 'Play coach voice'}
        >
          {isPlaying ? <Pause className="w-5 h-5 fill-white" /> : <Play className="w-5 h-5 fill-white translate-x-0.5" />}
        </button>

        {/* Dynamic Waveform Bars */}
        <div className="flex items-center gap-1 h-6 px-1">
          <span className={`w-1 bg-[#E10600] rounded-full transition-all ${isPlaying ? 'animate-wave-1' : 'h-2'}`} />
          <span className={`w-1 bg-[#E10600] rounded-full transition-all ${isPlaying ? 'animate-wave-2' : 'h-4'}`} />
          <span className={`w-1 bg-[#E10600] rounded-full transition-all ${isPlaying ? 'animate-wave-3' : 'h-5'}`} />
          <span className={`w-1 bg-[#E10600] rounded-full transition-all ${isPlaying ? 'animate-wave-4' : 'h-3'}`} />
          <span className={`w-1 bg-[#E10600] rounded-full transition-all ${isPlaying ? 'animate-wave-5' : 'h-2'}`} />
        </div>

        {/* Progress Scrubber and Times */}
        <div className="flex-1 flex flex-col gap-1 min-w-[120px]">
          <input
            type="range"
            min={0}
            max={duration || 100}
            value={currentTime}
            onChange={handleSeek}
            className="w-full h-1.5 bg-[#262626] rounded-lg appearance-none cursor-pointer accent-[#E10600]"
          />
          <div className="flex justify-between text-[11px] font-mono text-df-textMuted">
            <span>{formatSeconds(currentTime)}</span>
            <span>{formatSeconds(duration)}</span>
          </div>
        </div>

        {/* Speed Toggle (0.85x, 1.0x, 1.25x) */}
        <button
          onClick={cycleSpeed}
          className="px-2 py-1 rounded bg-[#1C1C1C] hover:bg-[#282828] text-white text-xs font-mono font-semibold border border-[#333333] hover:border-[#E10600]/60 transition shrink-0"
          title="Toggle playback speed"
        >
          {speed}x
        </button>

        {/* Replay */}
        {onReplay && (
          <button
            onClick={onReplay}
            className="p-1.5 rounded-lg bg-[#1C1C1C] hover:bg-[#282828] text-zinc-300 hover:text-white transition shrink-0"
            title="Replay cached voice"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        )}

        {/* Download Button */}
        <button
          onClick={handleDownload}
          className="p-1.5 rounded-lg bg-[#1C1C1C] hover:bg-[#282828] text-zinc-300 hover:text-white transition shrink-0"
          title="Download 44.1 kHz WAV Audio"
        >
          <Download className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

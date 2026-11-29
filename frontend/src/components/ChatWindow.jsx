import React, { useState, useRef, useEffect } from 'react';
import { Send, Mic, MicOff, Volume2, Sparkles, Flame, CheckCircle2, Sliders, Play, Download, RefreshCw, MessageSquare, Radio, AlertCircle } from 'lucide-react';
import AudioPlayer from './AudioPlayer';
import { QUICK_PROMPTS, COACHES } from '../data/coaches';
import { synthesizeDirect } from '../services/hfApi';

export default function ChatWindow({
  activeCoach,
  onSelectCoach,
  messages,
  isSending,
  onSendMessage,
  quotaState,
  wantVoice,
  onToggleVoiceMode,
  coolingNotice,
}) {
  const [activeTab, setActiveTab] = useState('ask'); // 'ask' | 'tts'
  const [inputText, setInputText] = useState('');
  const [cadenceSpeed, setCadenceSpeed] = useState(1.0);
  const [isListening, setIsListening] = useState(false);
  
  // Direct TTS Tab states
  const [ttsText, setTtsText] = useState(activeCoach.samplePrompt || '');
  const [ttsCoach, setTtsCoach] = useState(activeCoach);
  const [ttsSpeed, setTtsSpeed] = useState(1.0);
  const [isSynthesizing, setIsSynthesizing] = useState(false);
  const [ttsResultAudio, setTtsResultAudio] = useState(null);
  const [ttsStatusMsg, setTtsStatusMsg] = useState('');

  const messagesEndRef = useRef(null);
  const recognitionRef = useRef(null);

  // Synchronize TTS coach when activeCoach changes in sidebar
  useEffect(() => {
    setTtsCoach(activeCoach);
    setTtsText(activeCoach.samplePrompt || '');
  }, [activeCoach]);

  // Auto-scroll to bottom of messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isSending]);

  // Initialize Speech Recognition if supported
  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = false;
      recognition.lang = activeCoach.lang === 'ta' ? 'ta-IN' : 'en-IN';

      recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        setInputText(prev => (prev ? `${prev} ${transcript}` : transcript));
        setIsListening(false);
      };

      recognition.onerror = () => {
        setIsListening(false);
      };

      recognition.onend = () => {
        setIsListening(false);
      };

      recognitionRef.current = recognition;
    }
  }, [activeCoach]);

  const toggleMic = () => {
    if (!recognitionRef.current) {
      alert('Speech recognition is not supported in this browser. Please use Chrome or Edge.');
      return;
    }
    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      try {
        recognitionRef.current.lang = activeCoach.lang === 'ta' ? 'ta-IN' : 'en-IN';
        recognitionRef.current.start();
        setIsListening(true);
      } catch (err) {
        console.warn('Mic start error:', err);
        setIsListening(false);
      }
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!inputText.trim() || isSending) return;
    onSendMessage(inputText.trim(), cadenceSpeed);
    setInputText('');
  };

  const handleChipClick = (promptText) => {
    if (isSending) return;
    onSendMessage(promptText, cadenceSpeed);
  };

  const handleDirectSynthesize = async (e) => {
    e.preventDefault();
    if (!ttsText.trim() || isSynthesizing) return;
    setIsSynthesizing(true);
    setTtsStatusMsg('Synthesizing speech via Parler-TTS ZeroGPU...');
    setTtsResultAudio(null);

    const res = await synthesizeDirect({
      text: ttsText.trim(),
      coach: ttsCoach,
      speed: ttsSpeed,
    });

    setIsSynthesizing(false);
    if (res.success && res.audioUrl) {
      setTtsResultAudio(res.audioUrl);
      setTtsStatusMsg(res.statusMsg || 'Voice generated successfully (44.1 kHz)');
    } else {
      setTtsStatusMsg(res.error || 'Synthesis error. Space might be busy or cooling down.');
    }
  };

  return (
    <div className="flex-1 flex flex-col h-[calc(100vh-4rem)] bg-[#050505] relative overflow-hidden">
      {/* Studio Top Mode Selector Bar */}
      <div className="px-4 py-2 border-b border-[#222222] bg-[#0A0A0A] flex flex-wrap items-center justify-between gap-3 shrink-0">
        {/* Mode Toggle Tabs */}
        <div className="flex items-center gap-1 p-1 bg-[#141414] rounded-lg border border-[#222222]">
          <button
            onClick={() => setActiveTab('ask')}
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-md text-xs font-bold uppercase tracking-wider transition ${
              activeTab === 'ask'
                ? 'bg-[#E10600] text-white shadow-crimson-sm'
                : 'text-zinc-400 hover:text-white'
            }`}
          >
            <MessageSquare className="w-3.5 h-3.5" />
            <span>Ask Coach (Q&A)</span>
          </button>
          <button
            onClick={() => setActiveTab('tts')}
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-md text-xs font-bold uppercase tracking-wider transition ${
              activeTab === 'tts'
                ? 'bg-[#E10600] text-white shadow-crimson-sm'
                : 'text-zinc-400 hover:text-white'
            }`}
          >
            <Radio className="w-3.5 h-3.5" />
            <span>Direct TTS Studio</span>
          </button>
        </div>

        {/* Speed Slider & Voice Toggle (Visible in Q&A mode) */}
        {activeTab === 'ask' && (
          <div className="flex items-center gap-4 text-xs">
            {/* Cadence Speed Slider */}
            <div className="flex items-center gap-2 bg-[#141414] px-3 py-1.5 rounded-lg border border-[#222222]">
              <Sliders className="w-3.5 h-3.5 text-[#E10600]" />
              <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-400 hidden sm:inline">
                Speed:
              </span>
              <input
                type="range"
                min={0.85}
                max={1.25}
                step={0.05}
                value={cadenceSpeed}
                onChange={(e) => setCadenceSpeed(Number(e.target.value))}
                className="w-16 sm:w-20 h-1.5 bg-[#2A2A2A] rounded-lg appearance-none cursor-pointer accent-[#E10600]"
              />
              <span className="font-mono text-[11px] font-bold text-white w-8">
                {cadenceSpeed.toFixed(2)}x
              </span>
            </div>

            {/* Voice Reply Toggle */}
            <button
              onClick={onToggleVoiceMode}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-bold uppercase tracking-wider transition ${
                wantVoice
                  ? 'bg-red-950/40 border-[#E10600] text-white'
                  : 'bg-[#141414] border-[#2E2E2E] text-zinc-400 hover:text-white'
              }`}
              title={wantVoice ? 'Voice synthesis enabled' : 'Fast text-only mode (saves credits)'}
            >
              <Volume2 className={`w-3.5 h-3.5 ${wantVoice ? 'text-[#E10600]' : 'text-zinc-500'}`} />
              <span className="hidden sm:inline">{wantVoice ? 'Voice ON' : 'Text Only'}</span>
            </button>
          </div>
        )}
      </div>

      {/* Cooling Notice Banner */}
      {coolingNotice && (
        <div className="bg-red-950/80 border-b border-red-600/40 px-4 py-2 text-xs text-red-200 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2">
            <Flame className="w-4 h-4 text-[#E10600] shrink-0 animate-pulse" />
            <span>{coolingNotice}</span>
          </div>
        </div>
      )}

      {/* TAB 1: ASK COACH (Q&A) */}
      {activeTab === 'ask' && (
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* Active Coach Banner */}
          <div className="px-4 py-3 bg-[#0A0A0A] border-b border-[#1E1E1E] flex items-center justify-between">
            <div className="flex items-center gap-3">
              <img
                src={activeCoach.avatarUrl || '/coaches/kavitha.png'}
                alt={activeCoach.name}
                className="w-12 h-12 rounded-full object-cover border-2 border-[#E10600] shadow-crimson-sm"
                onError={(e) => { e.currentTarget.src = '/coaches/kavitha.png'; }}
              />
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="font-display text-2xl tracking-wider text-white uppercase leading-none">
                    Coach {activeCoach.name}
                  </h2>
                  <span className={`px-2 py-0.5 text-[10px] font-bold uppercase rounded ${
                    activeCoach.lang === 'ta' ? 'bg-red-950 text-red-300 border border-red-700/50' : 'bg-zinc-800 text-zinc-300 border border-zinc-700'
                  }`}>
                    {activeCoach.langLabel}
                  </span>
                </div>
                <p className="text-xs text-df-textMuted mt-0.5">
                  {activeCoach.role} • <span className="text-zinc-300">{activeCoach.specialty}</span>
                </p>
              </div>
            </div>

            <div className="hidden md:block text-right">
              <span className="px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider rounded bg-[#161616] text-[#E10600] border border-[#E10600]/30">
                {activeCoach.specialtyTag}
              </span>
              <p className="text-[10px] text-df-textMuted mt-1">44.1 kHz Studio Audio</p>
            </div>
          </div>

          {/* Messages Scroll Area */}
          <div className="flex-1 overflow-y-auto px-3 sm:px-6 py-4 space-y-4">
            {/* Welcome Coach Hero Card (shown at start) */}
            {messages.length === 0 && (
              <div className="max-w-2xl mx-auto my-6 text-center space-y-4">
                <div className="inline-block relative">
                  <img
                    src={activeCoach.avatarUrl || '/coaches/kavitha.png'}
                    alt={activeCoach.name}
                    className="w-24 h-24 rounded-full object-cover border-3 border-[#E10600] shadow-crimson-glow mx-auto"
                    onError={(e) => { e.currentTarget.src = '/coaches/kavitha.png'; }}
                  />
                  <span className="absolute bottom-1 right-1 w-5 h-5 rounded-full bg-[#E10600] border-2 border-black flex items-center justify-center text-[10px] text-white">
                    🔥
                  </span>
                </div>

                <div>
                  <h2 className="font-display text-3xl tracking-wider text-white uppercase">
                    Consult Coach {activeCoach.name}
                  </h2>
                  <p className="text-xs sm:text-sm text-df-textMuted max-w-md mx-auto mt-1">
                    {activeCoach.role} • {activeCoach.style}
                  </p>
                </div>

                <div className="p-3 bg-[#0E0E0E] border border-[#222222] rounded-xl max-w-md mx-auto text-xs text-zinc-300 italic">
                  "{activeCoach.samplePrompt}"
                </div>

                {/* 1-Click Quick Questions */}
                <div className="pt-2">
                  <p className="text-xs font-bold uppercase tracking-wider text-[#E10600] mb-2.5">
                    1-Click Quick Questions
                  </p>
                  <div className="flex flex-wrap justify-center gap-2 max-w-xl mx-auto">
                    {QUICK_PROMPTS.map((prompt, idx) => (
                      <button
                        key={idx}
                        onClick={() => handleChipClick(prompt.text)}
                        className="px-3 py-1.5 rounded-full text-xs bg-[#111111] hover:bg-[#1C1C1C] text-zinc-300 hover:text-white border border-[#262626] hover:border-[#E10600] transition active:scale-95 text-left"
                      >
                        {prompt.text}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Message Bubbles */}
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex flex-col ${msg.sender === 'user' ? 'items-end' : 'items-start'} max-w-3xl mx-auto`}
              >
                {/* Sender Tag */}
                <div className="flex items-center gap-1.5 mb-1 px-1 text-[11px] text-df-textMuted">
                  {msg.sender === 'user' ? (
                    <span className="font-bold uppercase tracking-wider text-zinc-400">You</span>
                  ) : (
                    <div className="flex items-center gap-1.5">
                      <span className="font-bold text-[#E10600] uppercase tracking-wider">
                        {msg.coachName || activeCoach.name}
                      </span>
                      <span className="text-[10px] px-1.5 py-0.2 rounded bg-[#1C1C1C] text-zinc-400 border border-[#2E2E2E]">
                        {msg.coachRole || activeCoach.role}
                      </span>
                      {msg.isVoice && (
                        <span className="flex items-center gap-1 text-[10px] text-emerald-400 font-semibold">
                          <Volume2 className="w-3 h-3" /> Voice
                        </span>
                      )}
                    </div>
                  )}
                  <span className="text-zinc-600">•</span>
                  <span className="text-zinc-500 font-mono text-[10px]">{msg.timestamp}</span>
                </div>

                {/* Bubble Content */}
                <div
                  className={`p-4 rounded-2xl max-w-[90%] sm:max-w-[85%] text-sm leading-relaxed shadow-lg ${
                    msg.sender === 'user'
                      ? 'bg-[#1C1C1C] border border-[#333333] text-white rounded-tr-none'
                      : 'bg-[#0E0E0E] border-l-4 border-l-[#E10600] border-t border-r border-b border-[#222222] text-zinc-100 rounded-tl-none'
                  }`}
                >
                  <p className={msg.isTamil ? 'font-tamil text-sm leading-relaxed' : ''}>
                    {msg.text}
                  </p>

                  {/* Inline Audio Player */}
                  {msg.audioUrl && (
                    <AudioPlayer
                      audioUrl={msg.audioUrl}
                      coachName={msg.coachName || activeCoach.name}
                      autoPlay={true}
                    />
                  )}

                  {/* Surface Backend Error or Notice (e.g. ZeroGPU cooling down) */}
                  {msg.backendError && (
                    <div className="mt-2.5 px-3 py-2 rounded-lg bg-red-950/70 border border-red-600/50 text-red-200 text-xs flex items-center gap-2">
                      <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
                      <span className="font-mono">{msg.backendError}</span>
                    </div>
                  )}

                  {msg.statusMsg && !msg.backendError && msg.audioUrl && (
                    <div className="mt-1 text-[10px] text-zinc-500 font-mono">
                      {msg.statusMsg}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {/* Speaking / Synthesizing Indicator */}
            {isSending && (
              <div className="flex flex-col items-start max-w-3xl mx-auto">
                <div className="flex items-center gap-1.5 mb-1 px-1 text-[11px] text-[#E10600] font-bold uppercase tracking-wider">
                  <Flame className="w-3.5 h-3.5 animate-pulse" />
                  <span>Coach {activeCoach.name} is speaking...</span>
                </div>
                <div className="p-4 rounded-2xl bg-[#0E0E0E] border border-[#E10600]/40 text-zinc-300 rounded-tl-none flex items-center gap-3">
                  <div className="flex items-center gap-1">
                    <span className="w-2 h-2 rounded-full bg-[#E10600] animate-bounce" />
                    <span className="w-2 h-2 rounded-full bg-[#E10600] animate-bounce [animation-delay:0.2s]" />
                    <span className="w-2 h-2 rounded-full bg-[#E10600] animate-bounce [animation-delay:0.4s]" />
                  </div>
                  <span className="text-xs font-semibold text-zinc-300">
                    Generating athletic response & 44.1 kHz voice synthesis...
                  </span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Bottom Prompt Bar & Input */}
          <div className="p-3 sm:p-4 border-t border-[#222222] bg-[#0A0A0A]">
            <form onSubmit={handleSubmit} className="max-w-3xl mx-auto flex items-center gap-2">
              {/* Mic / Speak Question Button */}
              <button
                type="button"
                onClick={toggleMic}
                className={`p-3 rounded-xl border transition-all ${
                  isListening
                    ? 'bg-red-600 text-white animate-pulse border-red-500 shadow-crimson-glow'
                    : 'bg-[#141414] hover:bg-[#202020] text-zinc-300 border-[#2E2E2E]'
                }`}
                title={isListening ? 'Listening... click to stop' : 'Speak Question (Mic)'}
              >
                {isListening ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
              </button>

              {/* Text Input */}
              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder={`Ask Coach ${activeCoach.name} (e.g. 'Push day workout' or 'தொப்பை குறைய')...`}
                disabled={isSending}
                className="flex-1 px-4 py-3 bg-[#121212] border border-[#2E2E2E] rounded-xl text-white placeholder-zinc-500 text-sm focus:outline-none focus:border-[#E10600] focus:ring-1 focus:ring-[#E10600] disabled:opacity-50"
              />

              {/* Crimson Send / Speak Button */}
              <button
                type="submit"
                disabled={!inputText.trim() || isSending}
                className={`px-5 py-3 rounded-xl font-display text-lg tracking-wider uppercase transition-all flex items-center gap-2 ${
                  isSending
                    ? 'bg-[#990000] text-zinc-300 cursor-not-allowed animate-pulse'
                    : !inputText.trim()
                    ? 'bg-[#222222] text-zinc-600 cursor-not-allowed'
                    : 'bg-[#E10600] hover:bg-[#FF1A1A] text-white shadow-crimson-sm active:scale-95'
                }`}
              >
                {isSending ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    <span>Speaking...</span>
                  </>
                ) : (
                  <>
                    <span>Ask Coach</span>
                    <Send className="w-4 h-4" />
                  </>
                )}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* TAB 2: DIRECT TTS STUDIO */}
      {activeTab === 'tts' && (
        <div className="flex-1 overflow-y-auto p-4 sm:p-8">
          <div className="max-w-2xl mx-auto bg-[#0E0E0E] border border-[#222222] rounded-2xl p-6 shadow-xl space-y-6">
            <div className="border-b border-[#222222] pb-4">
              <h2 className="font-display text-3xl tracking-wider text-white uppercase">
                Direct TTS Studio
              </h2>
              <p className="text-xs text-df-textMuted mt-1">
                Synthesize arbitrary English, Tamil, or Tanglish text directly using 10 specialized coach voices.
              </p>
            </div>

            <form onSubmit={handleDirectSynthesize} className="space-y-5">
              {/* Voice Selector */}
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-zinc-300 mb-2">
                  Select Coach Voice
                </label>
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                  {COACHES.map((c) => {
                    const isSel = ttsCoach.id === c.id;
                    return (
                      <button
                        key={c.id}
                        type="button"
                        onClick={() => {
                          setTtsCoach(c);
                          onSelectCoach(c);
                        }}
                        className={`p-2 rounded-xl border text-center transition flex flex-col items-center gap-1.5 ${
                          isSel
                            ? 'bg-[#1C1C1C] border-[#E10600] ring-1 ring-[#E10600]'
                            : 'bg-[#121212] border-[#222222] hover:border-[#333333]'
                        }`}
                      >
                        <img
                          src={c.avatarUrl || '/coaches/kavitha.png'}
                          alt={c.name}
                          className={`w-9 h-9 rounded-full object-cover border ${
                            isSel ? 'border-[#E10600]' : 'border-[#333333]'
                          }`}
                          onError={(e) => { e.currentTarget.src = '/coaches/kavitha.png'; }}
                        />
                        <div className="text-[11px] font-bold text-white leading-none truncate w-full">
                          {c.name}
                        </div>
                        <span className={`text-[9px] px-1 rounded uppercase font-bold ${
                          c.lang === 'ta' ? 'text-red-400 bg-red-950/60' : 'text-zinc-400 bg-zinc-800'
                        }`}>
                          {c.langLabel}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Text Input */}
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-zinc-300 mb-2">
                  Text to Synthesize
                </label>
                <textarea
                  rows={4}
                  value={ttsText}
                  onChange={(e) => setTtsText(e.target.value)}
                  placeholder="Enter Tamil Unicode script or English fitness instructions..."
                  className="w-full px-4 py-3 bg-[#121212] border border-[#2E2E2E] rounded-xl text-white placeholder-zinc-500 text-sm focus:outline-none focus:border-[#E10600] font-sans"
                />
              </div>

              {/* Speed Slider */}
              <div className="p-3 bg-[#121212] border border-[#222222] rounded-xl flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Sliders className="w-4 h-4 text-[#E10600]" />
                  <span className="text-xs font-bold uppercase tracking-wider text-zinc-300">
                    Cadence Speed:
                  </span>
                </div>
                <div className="flex items-center gap-3">
                  <input
                    type="range"
                    min={0.7}
                    max={1.4}
                    step={0.05}
                    value={ttsSpeed}
                    onChange={(e) => setTtsSpeed(Number(e.target.value))}
                    className="w-32 h-1.5 bg-[#2A2A2A] rounded-lg appearance-none cursor-pointer accent-[#E10600]"
                  />
                  <span className="font-mono text-xs font-bold text-white w-10">
                    {ttsSpeed.toFixed(2)}x
                  </span>
                </div>
              </div>

              {/* Synthesize Button */}
              <button
                type="submit"
                disabled={!ttsText.trim() || isSynthesizing}
                className={`w-full py-3.5 rounded-xl font-display text-xl tracking-wider uppercase transition-all flex items-center justify-center gap-2 ${
                  isSynthesizing
                    ? 'bg-[#990000] text-zinc-300 cursor-not-allowed animate-pulse'
                    : !ttsText.trim()
                    ? 'bg-[#222222] text-zinc-600 cursor-not-allowed'
                    : 'bg-[#E10600] hover:bg-[#FF1A1A] text-white shadow-crimson-sm active:scale-95'
                }`}
              >
                {isSynthesizing ? (
                  <>
                    <RefreshCw className="w-5 h-5 animate-spin" />
                    <span>Synthesizing Audio...</span>
                  </>
                ) : (
                  <>
                    <Play className="w-5 h-5 fill-white" />
                    <span>Synthesize Speech</span>
                  </>
                )}
              </button>
            </form>

            {/* Status Message */}
            {ttsStatusMsg && (
              <p className="text-xs text-center text-df-textMuted font-mono">
                {ttsStatusMsg}
              </p>
            )}

            {/* Generated Audio Player */}
            {ttsResultAudio && (
              <div className="pt-2">
                <p className="text-xs font-bold uppercase tracking-wider text-[#E10600] mb-2">
                  Generated Audio Result (44.1 kHz):
                </p>
                <AudioPlayer
                  audioUrl={ttsResultAudio}
                  coachName={ttsCoach.name}
                />
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

import React, { useState, useRef, useEffect } from 'react';
import { Send, Mic, Volume2, Sparkles, AlertCircle, Dumbbell, Flame, CheckCircle2 } from 'lucide-react';
import AudioPlayer from './AudioPlayer';
import { QUICK_PROMPTS } from '../data/coaches';

export default function ChatWindow({
  activeCoach,
  messages,
  isSending,
  onSendMessage,
  quotaState,
  wantVoice,
  onToggleVoiceMode,
  coolingNotice,
}) {
  const [inputText, setInputText] = useState('');
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Auto-scroll to bottom of messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isSending]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!inputText.trim() || isSending) return;
    onSendMessage(inputText.trim());
    setInputText('');
  };

  const handleChipClick = (promptText) => {
    if (isSending) return;
    onSendMessage(promptText);
  };

  return (
    <div className="flex-1 flex flex-col h-[calc(100vh-4rem)] bg-[#0B0E14] relative overflow-hidden">
      {/* ZeroGPU Cooling Notice Banner */}
      {coolingNotice && (
        <div className="bg-amber-950/80 border-b border-amber-500/40 px-4 py-2 text-xs text-amber-200 flex items-center justify-between shrink-0 animate-fade-in">
          <div className="flex items-center gap-2">
            <Flame className="w-4 h-4 text-amber-400 shrink-0 animate-pulse" />
            <span>{coolingNotice}</span>
          </div>
        </div>
      )}

      {/* Messages Scroll Area */}
      <div className="flex-1 overflow-y-auto px-3 sm:px-6 py-4 space-y-4">
        {/* Welcome Coach Hero Card (shown at start) */}
        {messages.length === 0 && (
          <div className="max-w-2xl mx-auto my-6 text-center space-y-4">
            <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-tr from-amber-500 via-orange-500 to-amber-600 p-0.5 shadow-xl shadow-amber-500/10">
              <div className="w-full h-full bg-slate-950 rounded-[14px] flex items-center justify-center text-3xl">
                {activeCoach.avatar}
              </div>
            </div>

            <div>
              <h2 className="text-xl font-bold text-slate-100 flex items-center justify-center gap-2">
                <span>Chat with Coach {activeCoach.name}</span>
                <span className={`px-2 py-0.5 text-xs rounded-full border ${activeCoach.bgBadge}`}>
                  {activeCoach.langLabel}
                </span>
              </h2>
              <p className="text-xs sm:text-sm text-slate-400 max-w-md mx-auto mt-1">
                {activeCoach.role} • {activeCoach.specialty}
              </p>
            </div>

            <p className="text-xs text-slate-400 italic bg-slate-900/60 border border-slate-800 rounded-xl p-3 max-w-md mx-auto">
              "{activeCoach.samplePrompt}"
            </p>

            {/* Quick Starter Prompt Chips */}
            <div className="pt-2">
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2.5">
                Suggested Questions
              </p>
              <div className="flex flex-wrap justify-center gap-2 max-w-xl mx-auto">
                {QUICK_PROMPTS.map((prompt, idx) => (
                  <button
                    key={idx}
                    onClick={() => handleChipClick(prompt.text)}
                    className="px-3 py-1.5 rounded-full text-xs bg-slate-900/90 hover:bg-slate-800 text-slate-300 hover:text-amber-400 border border-slate-800 hover:border-amber-500/40 transition active:scale-95 text-left"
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
            <div className="flex items-center gap-1.5 mb-1 px-1 text-[11px] text-slate-400">
              {msg.sender === 'user' ? (
                <span className="font-semibold text-slate-300">You</span>
              ) : (
                <div className="flex items-center gap-1.5">
                  <span className="font-semibold text-amber-400">{msg.coachName || activeCoach.name}</span>
                  <span className="text-[10px] px-1.5 py-0.2 rounded bg-slate-800 text-slate-400 border border-slate-700">
                    {msg.coachRole || activeCoach.role}
                  </span>
                  {msg.isVoice && (
                    <span className="flex items-center gap-1 text-[10px] text-emerald-400 font-semibold">
                      <Volume2 className="w-3 h-3" /> Voice
                    </span>
                  )}
                </div>
              )}
              <span className="text-slate-600">•</span>
              <span className="text-slate-500 font-mono text-[10px]">{msg.timestamp}</span>
            </div>

            {/* Bubble Content */}
            <div
              className={`p-3.5 sm:p-4 rounded-2xl max-w-[90%] sm:max-w-[85%] text-sm leading-relaxed shadow-md ${
                msg.sender === 'user'
                  ? 'bg-gradient-to-r from-amber-500 to-orange-500 text-slate-950 font-medium rounded-tr-none'
                  : 'bg-slate-900/90 border border-slate-800 text-slate-100 rounded-tl-none backdrop-blur-sm'
              }`}
            >
              {/* Text */}
              <p className={msg.isTamil ? 'font-tamil text-sm leading-relaxed' : ''}>
                {msg.text}
              </p>

              {/* Inline Custom Audio Player */}
              {msg.audioUrl && (
                <AudioPlayer
                  audioUrl={msg.audioUrl}
                  coachName={msg.coachName || activeCoach.name}
                />
              )}
            </div>
          </div>
        ))}

        {/* Typing / Synthesizing Indicator */}
        {isSending && (
          <div className="flex flex-col items-start max-w-3xl mx-auto">
            <div className="flex items-center gap-1.5 mb-1 px-1 text-[11px] text-slate-400">
              <span className="font-semibold text-amber-400">{activeCoach.name}</span>
              <span className="text-slate-500">•</span>
              <span className="text-slate-400 text-[10px]">Processing...</span>
            </div>

            <div className="p-3.5 rounded-2xl rounded-tl-none bg-slate-900/90 border border-amber-500/30 text-slate-300 flex items-center gap-3">
              <div className="flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-bounce" />
                <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-bounce [animation-delay:0.2s]" />
                <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-bounce [animation-delay:0.4s]" />
              </div>
              <span className="text-xs text-amber-300">
                {wantVoice && !quotaState.isExhausted
                  ? `Coach ${activeCoach.name} is synthesizing 44.1 kHz voice response...`
                  : `Coach ${activeCoach.name} is formulating advice...`}
              </span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Bar */}
      <div className="p-3 sm:p-4 border-t border-slate-800 bg-[#0E131D]/90 backdrop-blur-md shrink-0">
        <form onSubmit={handleSubmit} className="max-w-3xl mx-auto flex items-center gap-2">
          {/* Voice Mode Toggle Button */}
          <button
            type="button"
            onClick={onToggleVoiceMode}
            disabled={quotaState.isExhausted}
            className={`p-2.5 rounded-xl border transition flex items-center justify-center shrink-0 ${
              quotaState.isExhausted
                ? 'bg-slate-900 border-slate-800 text-slate-600 cursor-not-allowed opacity-60'
                : wantVoice
                ? 'bg-amber-500/20 border-amber-500/50 text-amber-400 hover:bg-amber-500/30'
                : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200'
            }`}
            title={
              quotaState.isExhausted
                ? `Daily voice quota reached (resets in ${quotaState.countdown?.formattedShort}). Unlimited free text chat active!`
                : wantVoice
                ? 'Voice synthesis enabled (1 credit)'
                : 'Text-only mode (conserves voice credits)'
            }
          >
            <Volume2 className={`w-5 h-5 ${wantVoice && !quotaState.isExhausted ? 'stroke-[2.5]' : ''}`} />
          </button>

          {/* Text Input */}
          <input
            ref={inputRef}
            type="text"
            placeholder={
              quotaState.isExhausted
                ? `Ask ${activeCoach.name} anything (Unlimited Free Text Mode active)...`
                : wantVoice
                ? `Ask ${activeCoach.name} in English, தமிழ், or Tanglish (Voice reply)...`
                : `Ask ${activeCoach.name} in English or தமிழ் (Text mode)...`
            }
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            disabled={isSending}
            className="flex-1 bg-slate-900/90 border border-slate-800 focus:border-amber-500/60 rounded-xl px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none transition"
          />

          {/* Send Button */}
          <button
            type="submit"
            disabled={!inputText.trim() || isSending}
            className="w-11 h-11 rounded-xl bg-gradient-to-tr from-amber-500 to-orange-500 hover:from-amber-400 hover:to-orange-400 disabled:from-slate-800 disabled:to-slate-800 disabled:text-slate-600 text-slate-950 font-bold flex items-center justify-center shadow-md shadow-amber-500/10 transition transform active:scale-95 shrink-0"
            aria-label="Send Message"
          >
            <Send className="w-5 h-5 translate-x-0.5" />
          </button>
        </form>

        {/* Footer Subtext */}
        <div className="max-w-3xl mx-auto mt-2 flex items-center justify-between text-[11px] text-slate-500 px-1">
          <span>
            {quotaState.isExhausted ? (
              <span className="text-amber-400 font-medium">
                ⚡ Voice quota resets at midnight ({quotaState.countdown?.formattedShort}). Unlimited text mode is 100% free!
              </span>
            ) : wantVoice ? (
              <span>⚡ Voice synthesis uses 1 daily credit • 44.1 kHz Studio Quality</span>
            ) : (
              <span>💬 Text-only mode active • Conserves your voice credits</span>
            )}
          </span>
          <span className="hidden sm:inline">Dream Fitness • Anna Nagar</span>
        </div>
      </div>
    </div>
  );
}

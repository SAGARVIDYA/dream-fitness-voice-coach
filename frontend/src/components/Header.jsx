import React from 'react';
import { Dumbbell, Zap, Clock, Menu, Info, Sparkles, Volume2, Trash2 } from 'lucide-react';

export default function Header({
  activeCoach,
  quotaState,
  onOpenQuotaModal,
  onToggleSidebar,
  onClearChat,
}) {
  const { remaining, max, percent, isExhausted, countdown } = quotaState;

  return (
    <header className="h-16 px-4 border-b border-slate-800 bg-[#0B0E14]/90 backdrop-blur-md flex items-center justify-between sticky top-0 z-30 shrink-0">
      {/* Left: Brand & Mobile Sidebar Toggle */}
      <div className="flex items-center gap-3">
        <button
          onClick={onToggleSidebar}
          className="lg:hidden p-2 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-200 transition"
          aria-label="Toggle Coach Sidebar"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-amber-500 via-orange-500 to-amber-600 flex items-center justify-center shadow-lg shadow-amber-500/20 text-slate-950 font-bold">
            <Dumbbell className="w-5 h-5 fill-slate-950" />
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <span className="font-extrabold text-sm sm:text-base tracking-tight bg-gradient-to-r from-amber-200 via-amber-400 to-orange-400 bg-clip-text text-transparent">
                Dream Fitness
              </span>
              <span className="hidden sm:inline-block px-1.5 py-0.5 rounded text-[10px] font-semibold bg-amber-500/20 text-amber-300 border border-amber-500/30">
                Anna Nagar
              </span>
            </div>
            <div className="text-[11px] text-slate-400 flex items-center gap-1.5">
              <span>AI Voice Coach</span>
              <span className="inline-block w-1 h-1 rounded-full bg-emerald-400 animate-pulse" />
              <span className="text-emerald-400 text-[10px] font-medium hidden md:inline">44.1 kHz Studio</span>
            </div>
          </div>
        </div>
      </div>

      {/* Right: Live Quota Pill & Actions */}
      <div className="flex items-center gap-2 sm:gap-3">
        {/* Prominent Live Quota Pill with Midnight Countdown */}
        <button
          onClick={onOpenQuotaModal}
          className={`flex items-center gap-2 px-3 py-1.5 rounded-full border transition-all transform active:scale-95 ${
            isExhausted
              ? 'bg-rose-950/40 border-rose-500/30 text-rose-300 hover:bg-rose-900/50 shadow-md shadow-rose-900/20'
              : 'bg-slate-900/80 border-amber-500/30 text-amber-300 hover:bg-slate-800/80 hover:border-amber-400 shadow-md shadow-amber-500/10'
          }`}
          title="Click to view daily voice credits and automatic midnight reset schedule"
        >
          {isExhausted ? (
            <>
              <Clock className="w-4 h-4 text-rose-400 animate-spin-slow shrink-0" />
              <div className="flex flex-col text-left">
                <span className="text-xs font-semibold leading-tight flex items-center gap-1">
                  0/{max} Voice Credits
                </span>
                <span className="text-[10px] text-rose-300/80 font-mono">
                  Resets in {countdown?.formattedShort || 'midnight'}
                </span>
              </div>
            </>
          ) : (
            <>
              <Zap className="w-4 h-4 text-amber-400 fill-amber-400 shrink-0" />
              <div className="flex flex-col text-left">
                <span className="text-xs font-semibold leading-tight">
                  {remaining}/{max} Voice Credits
                </span>
                {/* Mini progress track */}
                <div className="w-16 h-1 bg-slate-800 rounded-full mt-0.5 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-amber-400 to-orange-500 rounded-full transition-all duration-500"
                    style={{ width: `${percent}%` }}
                  />
                </div>
              </div>
            </>
          )}
          <Info className="w-3.5 h-3.5 text-slate-400 ml-0.5 hidden sm:block" />
        </button>

        {/* Clear Chat */}
        <button
          onClick={onClearChat}
          className="p-2 rounded-lg bg-slate-800/60 hover:bg-slate-800 text-slate-400 hover:text-rose-400 transition"
          title="Clear Conversation"
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    </header>
  );
}

import React from 'react';
import { Flame, Zap, Clock, Menu, Settings, Trash2 } from 'lucide-react';

export default function Header({
  activeCoach,
  quotaState,
  onOpenQuotaModal,
  onOpenSettings,
  onToggleSidebar,
  onClearChat,
}) {
  const { remaining, max, percent, isExhausted, countdown } = quotaState;

  return (
    <header className="h-16 px-4 sm:px-6 border-b border-[#222222] bg-[#0A0A0A]/95 backdrop-blur-md flex items-center justify-between sticky top-0 z-30 shrink-0">
      {/* Left: Brand & Mobile Sidebar Toggle */}
      <div className="flex items-center gap-3">
        <button
          onClick={onToggleSidebar}
          className="lg:hidden p-2 rounded-lg bg-[#141414] hover:bg-[#202020] text-zinc-300 border border-[#2E2E2E] transition"
          aria-label="Toggle Coach Sidebar"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#E10600] flex items-center justify-center shadow-crimson-sm text-white font-bold shrink-0">
            <Flame className="w-6 h-6 fill-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-display text-2xl tracking-wider text-white uppercase leading-none">
                Dream Fitness
              </span>
              <span className="px-1.5 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-[#E10600]/20 text-[#E10600] border border-[#E10600]/40">
                Anna Nagar
              </span>
            </div>
            <div className="text-[11px] text-df-textMuted flex items-center gap-1.5 mt-0.5">
              <span className="font-semibold uppercase tracking-wider text-zinc-400">AI Voice Coach</span>
              <span className="inline-block w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              <span className="text-emerald-400 text-[10px] font-mono hidden md:inline">44.1 kHz • ZeroGPU</span>
            </div>
          </div>
        </div>
      </div>

      {/* Center/Active coach info on tablet/desktop */}
      {activeCoach && (
        <div className="hidden xl:flex items-center gap-2.5 px-3 py-1.5 rounded-full bg-[#141414] border border-[#282828]">
          <img
            src={activeCoach.avatarUrl || '/coaches/kavitha.png'}
            alt={activeCoach.name}
            className="w-7 h-7 rounded-full object-cover border border-[#E10600]"
            onError={(e) => { e.currentTarget.src = '/coaches/kavitha.png'; }}
          />
          <div className="flex items-center gap-1.5 text-xs">
            <span className="font-semibold text-white">{activeCoach.name}</span>
            <span className="text-[10px] text-df-textMuted">({activeCoach.role})</span>
            <span className={`px-1.5 py-0.2 rounded text-[9px] font-bold uppercase ${
              activeCoach.lang === 'ta' ? 'bg-red-950 text-red-300 border border-red-700/50' : 'bg-zinc-800 text-zinc-300 border border-zinc-700'
            }`}>
              {activeCoach.langLabel}
            </span>
          </div>
        </div>
      )}

      {/* Right: Live Quota Pill, Settings & Actions */}
      <div className="flex items-center gap-2 sm:gap-3">
        {/* Prominent Live Quota Pill with Midnight Countdown */}
        <button
          onClick={onOpenQuotaModal}
          className={`flex items-center gap-2 px-3 py-1.5 rounded-full border transition-all transform active:scale-95 ${
            isExhausted
              ? 'bg-red-950/40 border-red-600/40 text-red-300 hover:bg-red-900/50 shadow-crimson-sm'
              : 'bg-[#141414] border-[#E10600]/40 text-white hover:bg-[#1E1E1E] hover:border-[#E10600] shadow-crimson-sm'
          }`}
          title="Daily Free Voice Credits — Resets at Midnight"
        >
          {isExhausted ? (
            <>
              <Clock className="w-4 h-4 text-red-400 shrink-0" />
              <div className="flex flex-col text-left">
                <span className="text-xs font-bold leading-tight flex items-center gap-1 text-red-300">
                  0/{max} CREDITS
                </span>
                <span className="text-[9px] text-red-400/80 font-mono">
                  Resets in {countdown?.formattedShort || 'midnight'}
                </span>
              </div>
            </>
          ) : (
            <>
              <Zap className="w-4 h-4 text-[#E10600] fill-[#E10600] shrink-0" />
              <div className="flex flex-col text-left">
                <span className="text-xs font-bold leading-tight tracking-wider uppercase text-zinc-200">
                  <span className="text-[#E10600] font-extrabold">{remaining}</span>/{max} CREDITS
                </span>
                {/* Mini crimson progress track */}
                <div className="w-16 h-1 bg-[#222222] rounded-full mt-0.5 overflow-hidden">
                  <div
                    className="h-full bg-[#E10600] rounded-full transition-all duration-500"
                    style={{ width: `${percent}%` }}
                  />
                </div>
              </div>
            </>
          )}
        </button>

        {/* Backend Settings (⚙️) */}
        <button
          onClick={onOpenSettings}
          className="p-2 rounded-lg bg-[#141414] hover:bg-[#202020] text-zinc-300 hover:text-white border border-[#2A2A2A] transition"
          title="Backend Space & Model Settings"
        >
          <Settings className="w-4 h-4" />
        </button>

        {/* Clear Chat */}
        <button
          onClick={onClearChat}
          className="p-2 rounded-lg bg-[#141414] hover:bg-red-950/40 text-df-textMuted hover:text-red-400 border border-[#2A2A2A] hover:border-red-600/40 transition"
          title="Clear Conversation"
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    </header>
  );
}

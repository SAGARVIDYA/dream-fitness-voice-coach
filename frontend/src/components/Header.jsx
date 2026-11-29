import React from 'react';
import { Flame, Zap, Menu, Settings, Trash2, Infinity as InfinityIcon } from 'lucide-react';

export default function Header({
  activeCoach,
  quotaState,
  onOpenQuotaModal,
  onOpenSettings,
  onToggleSidebar,
  onClearChat,
}) {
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
              <span className="text-emerald-400 text-[10px] font-mono hidden md:inline">44.1 kHz • Indic Parler-TTS</span>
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

      {/* Right: Unlimited Voice Pill, Settings & Actions */}
      <div className="flex items-center gap-2 sm:gap-3">
        {/* Sleek Red & Black ∞ UNLIMITED VOICE Status Badge */}
        <button
          onClick={onOpenQuotaModal}
          className="flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#141414] border border-[#E10600]/60 hover:border-[#E10600] hover:bg-[#1E1E1E] text-white shadow-crimson-sm transition-all transform active:scale-95 group"
          title="Unlimited Voice Mode Active — Zero daily caps"
        >
          <div className="w-5 h-5 rounded-full bg-[#E10600]/20 border border-[#E10600] flex items-center justify-center text-[#E10600] group-hover:bg-[#E10600] group-hover:text-white transition-colors">
            <span className="text-sm font-black leading-none -translate-y-px">∞</span>
          </div>
          <div className="flex flex-col text-left">
            <span className="text-xs font-black tracking-wider uppercase text-zinc-100 flex items-center gap-1">
              <span>UNLIMITED VOICE</span>
            </span>
            <span className="text-[9px] text-[#E10600] font-mono leading-none">
              ZeroGPU • No Limits
            </span>
          </div>
        </button>

        {/* Backend Settings (⚙️) */}
        <button
          onClick={onOpenSettings}
          className="p-2 rounded-lg bg-[#141414] hover:bg-[#202020] text-zinc-300 hover:text-white border border-[#2A2A2A] hover:border-[#E10600]/60 transition"
          title="Backend Space & Google Colab GPU Settings"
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

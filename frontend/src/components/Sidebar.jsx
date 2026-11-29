import React, { useState } from 'react';
import { X, Search, Users, Flame } from 'lucide-react';
import { COACHES } from '../data/coaches';

export default function Sidebar({
  isOpen,
  onClose,
  activeCoach,
  onSelectCoach,
}) {
  const [filterLang, setFilterLang] = useState('all'); // 'all' | 'ta' | 'en'
  const [searchQuery, setSearchQuery] = useState('');

  const filteredCoaches = COACHES.filter((c) => {
    const matchesLang = filterLang === 'all' || c.lang === filterLang;
    const q = searchQuery.toLowerCase().trim();
    const matchesSearch =
      !q ||
      c.name.toLowerCase().includes(q) ||
      c.role.toLowerCase().includes(q) ||
      c.specialty.toLowerCase().includes(q) ||
      c.specialtyTag.toLowerCase().includes(q);
    return matchesLang && matchesSearch;
  });

  const tamilCount = COACHES.filter(c => c.lang === 'ta').length;
  const englishCount = COACHES.filter(c => c.lang === 'en').length;

  return (
    <>
      {/* Mobile Backdrop */}
      {isOpen && (
        <div
          onClick={onClose}
          className="fixed inset-0 bg-black/80 backdrop-blur-sm z-40 lg:hidden transition-opacity"
        />
      )}

      {/* Sidebar Drawer */}
      <aside
        className={`fixed lg:static top-0 left-0 bottom-0 w-80 bg-[#0A0A0A] border-r border-[#222222] flex flex-col z-50 transition-transform duration-300 ease-in-out shrink-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Drawer Header */}
        <div className="p-4 border-b border-[#222222] bg-[#0E0E0E] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Flame className="w-5 h-5 text-[#E10600] fill-[#E10600]" />
            <h2 className="font-display text-lg tracking-wider text-white uppercase">
              Dream Fitness Coaches
            </h2>
            <span className="text-xs px-2 py-0.5 rounded-full bg-[#1A1A1A] text-[#E10600] border border-[#E10600]/30 font-bold font-mono">
              10
            </span>
          </div>
          <button
            onClick={onClose}
            className="lg:hidden p-1.5 rounded-lg bg-[#141414] text-zinc-400 hover:text-white"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Search & Language Filter Tabs */}
        <div className="p-3 border-b border-[#222222] space-y-2.5 bg-[#0A0A0A]">
          {/* Search Bar */}
          <div className="relative">
            <Search className="w-4 h-4 text-df-textMuted absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search coach, HIIT, Strength, Diet..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 text-xs bg-[#141414] border border-[#2A2A2A] rounded-lg text-white placeholder-zinc-500 focus:outline-none focus:border-[#E10600]"
            />
          </div>

          {/* Filter Pills */}
          <div className="flex gap-1.5 p-1 bg-[#141414] rounded-lg border border-[#222222]">
            <button
              onClick={() => setFilterLang('all')}
              className={`flex-1 py-1 text-xs font-bold uppercase tracking-wider rounded-md transition ${
                filterLang === 'all'
                  ? 'bg-[#E10600] text-white shadow-crimson-sm'
                  : 'text-zinc-400 hover:text-white'
              }`}
            >
              All (10)
            </button>
            <button
              onClick={() => setFilterLang('ta')}
              className={`flex-1 py-1 text-xs font-bold rounded-md transition font-tamil ${
                filterLang === 'ta'
                  ? 'bg-[#E10600] text-white shadow-crimson-sm'
                  : 'text-zinc-400 hover:text-white'
              }`}
            >
              தமிழ் ({tamilCount})
            </button>
            <button
              onClick={() => setFilterLang('en')}
              className={`flex-1 py-1 text-xs font-bold uppercase tracking-wider rounded-md transition ${
                filterLang === 'en'
                  ? 'bg-[#E10600] text-white shadow-crimson-sm'
                  : 'text-zinc-400 hover:text-white'
              }`}
            >
              EN ({englishCount})
            </button>
          </div>
        </div>

        {/* Coach List */}
        <div className="flex-1 overflow-y-auto p-2.5 space-y-2">
          {filteredCoaches.map((coach) => {
            const isActive = activeCoach.id === coach.id;
            return (
              <div
                key={coach.id}
                onClick={() => {
                  onSelectCoach(coach);
                  onClose();
                }}
                className={`group p-2.5 rounded-xl border transition-all cursor-pointer relative ${
                  isActive
                    ? 'bg-[#151515] border-[#E10600] shadow-crimson-sm ring-1 ring-[#E10600]/40'
                    : 'bg-[#0E0E0E] hover:bg-[#151515] border-[#1F1F1F] hover:border-[#333333]'
                }`}
              >
                {/* Active Indicator Dot */}
                {isActive && (
                  <span className="absolute right-3 top-3 w-2 h-2 rounded-full bg-[#E10600] shadow-[0_0_8px_#E10600] animate-pulse" />
                )}

                <div className="flex items-center gap-3">
                  {/* Coach Portrait Avatar Image */}
                  <div className="relative shrink-0">
                    <img
                      src={coach.avatarUrl || '/coaches/kavitha.png'}
                      alt={coach.name}
                      className={`w-12 h-12 rounded-full object-cover border-2 transition-transform duration-200 group-hover:scale-105 ${
                        isActive ? 'border-[#E10600] ring-2 ring-[#E10600]/50' : 'border-[#333333]'
                      }`}
                      onError={(e) => {
                        e.currentTarget.style.display = 'none';
                        e.currentTarget.nextSibling.style.display = 'flex';
                      }}
                    />
                    {/* Fallback emoji avatar */}
                    <div 
                      style={{ display: 'none' }}
                      className="w-12 h-12 rounded-full bg-[#1A1A1A] border-2 border-[#E10600] items-center justify-center text-xl"
                    >
                      {coach.avatar}
                    </div>
                  </div>

                  {/* Coach Info */}
                  <div className="flex-1 min-w-0 pr-3">
                    <div className="flex items-center gap-1.5">
                      <h3 className={`text-sm font-bold truncate ${isActive ? 'text-[#E10600]' : 'text-white group-hover:text-red-400'}`}>
                        {coach.name}
                      </h3>
                      <span className={`px-1.5 py-0.2 rounded text-[9px] font-bold uppercase ${
                        coach.lang === 'ta' ? 'bg-red-950/60 text-red-300 border border-red-700/40' : 'bg-[#1C1C1C] text-zinc-300 border border-zinc-700'
                      }`}>
                        {coach.langLabel}
                      </span>
                    </div>

                    <p className="text-[11px] text-zinc-400 truncate mt-0.5 font-medium">
                      {coach.role}
                    </p>

                    <div className="flex items-center gap-1.5 mt-1.5">
                      <span className="px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wider rounded bg-[#1C1C1C] text-zinc-300 border border-[#2E2E2E]">
                        {coach.specialtyTag}
                      </span>
                      <span className="text-[10px] text-df-textMuted truncate">
                        • {coach.style.split(',')[0]}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}

          {filteredCoaches.length === 0 && (
            <div className="text-center py-10 text-df-textMuted text-xs">
              No coaches match your search criteria.
            </div>
          )}
        </div>

        {/* Footer info: Gym Timings & Free Trial */}
        <div className="p-3 border-t border-[#222222] bg-[#0E0E0E] text-[11px] text-zinc-400 space-y-1">
          <div className="flex items-center justify-between font-semibold text-zinc-300">
            <span>📍 Anna Nagar East, Chennai</span>
            <span className="text-[#E10600] font-bold uppercase">Pass Available</span>
          </div>
          <div className="text-df-textMuted text-[10px]">
            Open Daily: 5:30 AM – 10:30 PM • Cardio • Strength • Steam
          </div>
        </div>
      </aside>
    </>
  );
}

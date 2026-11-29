import React, { useState } from 'react';
import { X, Search, Sparkles, Volume2, Globe, Users, Flame } from 'lucide-react';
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
          className="fixed inset-0 bg-black/70 backdrop-blur-sm z-40 lg:hidden transition-opacity"
        />
      )}

      {/* Sidebar Drawer */}
      <aside
        className={`fixed lg:static top-0 left-0 bottom-0 w-80 bg-[#0E131D] border-r border-slate-800 flex flex-col z-50 transition-transform duration-300 ease-in-out shrink-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Drawer Header */}
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Users className="w-5 h-5 text-amber-500" />
            <h2 className="font-bold text-sm tracking-wide text-slate-100 uppercase">
              Dream Fitness Coaches
            </h2>
            <span className="text-xs px-2 py-0.5 rounded-full bg-slate-800 text-amber-400 font-semibold font-mono">
              10
            </span>
          </div>
          <button
            onClick={onClose}
            className="lg:hidden p-1.5 rounded-lg bg-slate-800 text-slate-400 hover:text-white"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Search & Language Filter Tabs */}
        <div className="p-3 border-b border-slate-800/80 space-y-2.5">
          {/* Search Bar */}
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search coach, specialty (HIIT, Strength)..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 text-xs bg-slate-900 border border-slate-800 rounded-lg text-slate-200 placeholder-slate-500 focus:outline-none focus:border-amber-500/60"
            />
          </div>

          {/* Filter Pills */}
          <div className="flex gap-1.5 p-1 bg-slate-900/90 rounded-lg border border-slate-800">
            <button
              onClick={() => setFilterLang('all')}
              className={`flex-1 py-1 text-xs font-semibold rounded-md transition ${
                filterLang === 'all'
                  ? 'bg-amber-500 text-slate-950 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              All (10)
            </button>
            <button
              onClick={() => setFilterLang('ta')}
              className={`flex-1 py-1 text-xs font-semibold rounded-md transition font-tamil ${
                filterLang === 'ta'
                  ? 'bg-amber-500 text-slate-950 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              தமிழ் ({tamilCount})
            </button>
            <button
              onClick={() => setFilterLang('en')}
              className={`flex-1 py-1 text-xs font-semibold rounded-md transition ${
                filterLang === 'en'
                  ? 'bg-amber-500 text-slate-950 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              English ({englishCount})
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
                className={`group p-3 rounded-xl border transition-all cursor-pointer relative ${
                  isActive
                    ? 'bg-gradient-to-r from-slate-900 via-amber-950/20 to-slate-900 border-amber-500/60 shadow-lg shadow-amber-500/5 ring-1 ring-amber-500/20'
                    : 'bg-slate-900/40 hover:bg-slate-800/60 border-slate-800/80 hover:border-slate-700'
                }`}
              >
                {/* Active Indicator Dot */}
                {isActive && (
                  <span className="absolute right-3 top-3 w-2 h-2 rounded-full bg-amber-400 shadow-sm shadow-amber-400 animate-pulse" />
                )}

                <div className="flex items-start gap-3">
                  {/* Coach Avatar */}
                  <div className={`w-11 h-11 rounded-xl bg-gradient-to-br ${coach.accentColor} p-0.5 shrink-0 shadow-md`}>
                    <div className="w-full h-full bg-slate-950 rounded-[10px] flex items-center justify-center text-xl">
                      {coach.avatar}
                    </div>
                  </div>

                  {/* Coach Info */}
                  <div className="flex-1 min-w-0 pr-3">
                    <div className="flex items-center gap-1.5">
                      <h3 className={`text-sm font-bold truncate ${isActive ? 'text-amber-300' : 'text-slate-200 group-hover:text-white'}`}>
                        {coach.name}
                      </h3>
                      <span className={`px-1.5 py-0.2 rounded text-[10px] font-semibold border ${coach.bgBadge}`}>
                        {coach.langLabel}
                      </span>
                    </div>

                    <p className="text-[11px] text-slate-400 truncate mt-0.5">
                      {coach.role}
                    </p>

                    <div className="flex items-center gap-1.5 mt-2">
                      <span className="px-2 py-0.5 text-[10px] font-semibold rounded-md bg-slate-800 text-slate-300 border border-slate-700/60">
                        {coach.specialtyTag}
                      </span>
                      <span className="text-[10px] text-slate-500 truncate">
                        • {coach.style.split(',')[0]}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}

          {filteredCoaches.length === 0 && (
            <div className="text-center py-10 text-slate-500 text-xs">
              No coaches match your search criteria.
            </div>
          )}
        </div>

        {/* Footer info: Gym Timings & Free Trial */}
        <div className="p-3 border-t border-slate-800 bg-slate-950/60 text-[11px] text-slate-400 space-y-1">
          <div className="flex items-center justify-between font-semibold text-slate-300">
            <span>📍 Anna Nagar 2nd Ave</span>
            <span className="text-amber-400">Free Trial</span>
          </div>
          <div className="text-slate-500">
            Open Daily: 5:30 AM – 10:30 PM
          </div>
        </div>
      </aside>
    </>
  );
}

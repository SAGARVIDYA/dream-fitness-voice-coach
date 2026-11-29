import React from 'react';
import { X, Zap, Clock, ShieldCheck, MapPin, Dumbbell, Flame } from 'lucide-react';

export default function QuotaModal({ isOpen, onClose, quotaState }) {
  if (!isOpen) return null;

  const { remaining, max, percent, isExhausted, countdown } = quotaState;

  return (
    <div className="fixed inset-0 bg-black/85 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-[#0E0E0E] border-2 border-[#222222] rounded-2xl max-w-md w-full p-6 shadow-crimson-glow relative overflow-hidden">
        {/* Glow ambient background */}
        <div className="absolute -top-24 -right-24 w-48 h-48 bg-[#E10600]/10 rounded-full blur-3xl pointer-events-none" />

        {/* Modal Header */}
        <div className="flex items-center justify-between pb-4 border-b border-[#222222]">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-[#E10600]/20 text-[#E10600] border border-[#E10600]/40 flex items-center justify-center font-bold">
              <Zap className="w-4 h-4 fill-[#E10600]" />
            </div>
            <div>
              <h3 className="font-display text-xl tracking-wider text-white uppercase leading-tight">
                Daily Voice Credits
              </h3>
              <p className="text-[11px] text-df-textMuted">Dream Fitness Studio Quota System</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg bg-[#141414] text-zinc-400 hover:text-white transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Quota Progress Card */}
        <div className="my-5 p-4 rounded-xl bg-[#141414] border border-[#262626]">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold uppercase tracking-wider text-zinc-400">
              Voice Replies Left Today
            </span>
            <span className="text-sm font-bold text-[#E10600] font-mono">
              {remaining} / {max} CREDITS
            </span>
          </div>

          {/* Progress Bar */}
          <div className="w-full h-2.5 bg-[#222222] rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${
                isExhausted ? 'bg-[#990000]' : 'bg-[#E10600]'
              }`}
              style={{ width: `${percent}%` }}
            />
          </div>

          {/* Countdown until reset */}
          <div className="flex items-center justify-between mt-3 text-xs text-zinc-400">
            <span className="flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-[#E10600]" />
              <span>Automatic midnight reset in:</span>
            </span>
            <span className="font-mono font-bold text-white">
              {countdown?.formattedFull || '0h 00m 00s'}
            </span>
          </div>
        </div>

        {/* Rules & Benefits */}
        <div className="space-y-3 text-xs text-zinc-300">
          <div className="flex items-start gap-2.5">
            <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-white">10 Free High-Fidelity Voice Replies Daily</p>
              <p className="text-zinc-400 mt-0.5 leading-relaxed">
                Synthesized at 44.1 kHz via Parler-TTS on ZeroGPU. Replaying already-synthesized responses is always free and uses zero credits.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-2.5">
            <Flame className="w-4 h-4 text-[#E10600] shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-white">Unlimited 100% Free Text Mode</p>
              <p className="text-zinc-400 mt-0.5 leading-relaxed">
                Even with 0 credits, enjoy unlimited conversations with all 10 coaches in English, தமிழ், and Tanglish.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-2.5">
            <Dumbbell className="w-4 h-4 text-orange-400 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-white">Dream Fitness Studio — Anna Nagar East</p>
              <p className="text-zinc-400 mt-0.5 leading-relaxed">
                2nd Avenue, Anna Nagar East, Chennai. Open 5:30 AM – 10:30 PM. Certified personal trainers & Free Trial pass.
              </p>
            </div>
          </div>
        </div>

        {/* Modal Action */}
        <button
          onClick={onClose}
          className="w-full mt-6 py-3 rounded-xl bg-[#E10600] hover:bg-[#FF1A1A] text-white font-display text-lg tracking-wider uppercase transition shadow-crimson-sm"
        >
          Got It, Let's Train!
        </button>
      </div>
    </div>
  );
}

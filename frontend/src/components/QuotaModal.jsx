import React from 'react';
import { X, Zap, Clock, ShieldCheck, MapPin, Dumbbell, Sparkles } from 'lucide-react';

export default function QuotaModal({ isOpen, onClose, quotaState }) {
  if (!isOpen) return null;

  const { remaining, max, percent, isExhausted, countdown } = quotaState;

  return (
    <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-[#121721] border border-slate-800 rounded-2xl max-w-md w-full p-6 shadow-2xl relative overflow-hidden animate-scale-up">
        {/* Glow ambient background */}
        <div className="absolute -top-24 -right-24 w-48 h-48 bg-amber-500/10 rounded-full blur-3xl pointer-events-none" />

        {/* Modal Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-amber-500/20 text-amber-400 border border-amber-500/30 flex items-center justify-center font-bold">
              <Zap className="w-4 h-4 fill-amber-400" />
            </div>
            <h3 className="font-bold text-base text-slate-100">
              Daily Voice Quota & Credits
            </h3>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg bg-slate-800/80 text-slate-400 hover:text-white transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Quota Progress Card */}
        <div className="my-5 p-4 rounded-xl bg-slate-900/90 border border-slate-800">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wide">
              Voice Replies Left Today
            </span>
            <span className="text-sm font-bold text-amber-400 font-mono">
              {remaining} / {max}
            </span>
          </div>

          {/* Progress Bar */}
          <div className="w-full h-2.5 bg-slate-800 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${
                isExhausted
                  ? 'bg-rose-500'
                  : 'bg-gradient-to-r from-amber-400 via-orange-500 to-amber-500'
              }`}
              style={{ width: `${percent}%` }}
            />
          </div>

          {/* Countdown until reset */}
          <div className="flex items-center justify-between mt-3 text-xs text-slate-400">
            <span className="flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-amber-400" />
              <span>Resets automatically at midnight:</span>
            </span>
            <span className="font-mono font-bold text-slate-200">
              {countdown?.formattedFull || '0h 00m 00s'}
            </span>
          </div>
        </div>

        {/* Rules & Benefits */}
        <div className="space-y-3 text-xs text-slate-300">
          <div className="flex items-start gap-2.5">
            <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-slate-200">10 Free High-Fidelity Voice Replies Every Day</p>
              <p className="text-slate-400 mt-0.5 leading-relaxed">
                Powered by Parler-TTS 44.1 kHz studio synthesis. Replaying past responses does not cost extra credits.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-2.5">
            <Sparkles className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-slate-200">Unlimited 100% Free Text Mode</p>
              <p className="text-slate-400 mt-0.5 leading-relaxed">
                Even if your voice credits reach zero, you can continue chatting with all 10 coaches in English, தமிழ், or Tanglish without any limits!
              </p>
            </div>
          </div>

          <div className="flex items-start gap-2.5">
            <Dumbbell className="w-4 h-4 text-orange-400 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-slate-200">Visit Dream Fitness Anna Nagar</p>
              <p className="text-slate-400 mt-0.5 leading-relaxed">
                Located on 2nd Avenue, near Roundtana. Open 5:30 AM to 10:30 PM daily with certified personal trainers and Free Trials.
              </p>
            </div>
          </div>
        </div>

        {/* Modal Action */}
        <button
          onClick={onClose}
          className="w-full mt-6 py-2.5 rounded-xl bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-400 hover:to-orange-400 text-slate-950 font-bold text-xs uppercase tracking-wider transition shadow-lg shadow-amber-500/20"
        >
          Got It, Let's Train!
        </button>
      </div>
    </div>
  );
}

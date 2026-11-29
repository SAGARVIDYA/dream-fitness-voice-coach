import React from 'react';
import { X, Zap, ShieldCheck, Dumbbell, Flame, CheckCircle2, Server, Sparkles } from 'lucide-react';

export default function QuotaModal({ isOpen, onClose, quotaState }) {
  if (!isOpen) return null;

  const { totalGenerated } = quotaState;

  return (
    <div className="fixed inset-0 bg-black/85 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-[#0E0E0E] border-2 border-[#222222] rounded-2xl max-w-md w-full p-6 shadow-crimson-glow relative overflow-hidden">
        {/* Glow ambient background */}
        <div className="absolute -top-24 -right-24 w-48 h-48 bg-[#E10600]/10 rounded-full blur-3xl pointer-events-none" />

        {/* Modal Header */}
        <div className="flex items-center justify-between pb-4 border-b border-[#222222]">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-[#E10600]/20 text-[#E10600] border border-[#E10600]/40 flex items-center justify-center font-bold">
              <span className="text-xl font-black">∞</span>
            </div>
            <div>
              <h3 className="font-display text-2xl tracking-wider text-white uppercase leading-tight">
                Unlimited Voice Mode
              </h3>
              <p className="text-[11px] text-df-textMuted font-mono">Dream Fitness Vercel Edition • Zero Caps</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg bg-[#141414] text-zinc-400 hover:text-white transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Unlimited Status Card */}
        <div className="my-5 p-4 rounded-xl bg-[#141414] border border-[#262626]">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold uppercase tracking-wider text-zinc-400">
              Voice Quota Status
            </span>
            <span className="text-xs font-bold text-emerald-400 flex items-center gap-1.5 uppercase font-mono">
              <CheckCircle2 className="w-4 h-4" /> ACTIVE & UNLIMITED
            </span>
          </div>

          <div className="w-full h-2.5 bg-[#222222] rounded-full overflow-hidden">
            <div className="h-full rounded-full bg-gradient-to-r from-[#E10600] to-orange-500 w-full animate-pulse" />
          </div>

          <div className="flex items-center justify-between mt-3 text-xs text-zinc-400">
            <span>Total Voice Responses Generated:</span>
            <span className="font-mono font-bold text-white text-sm">
              {totalGenerated || 0}
            </span>
          </div>
        </div>

        {/* Features & Benefits */}
        <div className="space-y-3.5 text-xs text-zinc-300">
          <div className="flex items-start gap-2.5">
            <Sparkles className="w-4 h-4 text-[#E10600] shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-white">100% Unrestricted Daily Voice</p>
              <p className="text-zinc-400 mt-0.5 leading-relaxed">
                Ask endless workout splits, form checks, and diet plans. The 10-credit daily cap has been removed so you can train without interruption.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-2.5">
            <Server className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-white">ZeroGPU & Google Colab Backup Support</p>
              <p className="text-zinc-400 mt-0.5 leading-relaxed">
                Connects directly to Hugging Face ZeroGPU or your private Google Colab + Ngrok GPU instance via the ⚙️ Settings modal.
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

import React, { useState, useEffect } from 'react';
import { Settings, X, Globe, CheckCircle2, AlertCircle, RefreshCw, Zap, Key } from 'lucide-react';
import { getSpaceUrl, setSpaceUrl, resetSpaceUrl, testSpaceConnection, DEFAULT_SPACE_URL, getHfToken, setHfToken } from '../services/hfApi';

export function SettingsModal({ isOpen, onClose }) {
  const [currentUrl, setCurrentUrl] = useState('');
  const [inputUrl, setInputUrl] = useState('');
  const [hfToken, setHfTokenState] = useState('');
  const [testStatus, setTestStatus] = useState(null); // 'testing' | 'success' | 'failed' | null
  const [testMessage, setTestMessage] = useState('');
  const [savedSuccess, setSavedSuccess] = useState(false);

  useEffect(() => {
    if (isOpen) {
      const active = getSpaceUrl();
      setCurrentUrl(active);
      setInputUrl(active);
      setHfTokenState(getHfToken());
      setTestStatus(null);
      setTestMessage('');
      setSavedSuccess(false);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleTest = async () => {
    const target = inputUrl.trim() || DEFAULT_SPACE_URL;
    setTestStatus('testing');
    setTestMessage('Pinging backend endpoint...');
    const ok = await testSpaceConnection(target);
    if (ok) {
      setTestStatus('success');
      setTestMessage('Endpoint reachable! Hugging Face Space is live.');
    } else {
      setTestStatus('failed');
      setTestMessage('Could not reach endpoint. Please check URL or network access.');
    }
  };

  const handleSave = () => {
    const target = inputUrl.trim();
    setSpaceUrl(target);
    setHfToken(hfToken.trim());
    setCurrentUrl(getSpaceUrl());
    setSavedSuccess(true);
    setTimeout(() => {
      setSavedSuccess(false);
      onClose();
    }, 1200);
  };

  const handleReset = () => {
    resetSpaceUrl();
    setHfToken('');
    setHfTokenState('');
    const active = getSpaceUrl();
    setCurrentUrl(active);
    setInputUrl(active);
    setTestStatus(null);
    setTestMessage('Reset to official Hugging Face Space.');
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
      <div 
        className="w-full max-w-lg bg-[#0E0E0E] border-2 border-[#222222] rounded-xl shadow-crimson-glow overflow-hidden transition-all"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#222222] bg-[#0A0A0A]">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-[#E10600]/10 border border-[#E10600]/40 flex items-center justify-center text-[#E10600]">
              <Settings className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-display text-2xl tracking-wider text-white uppercase">Backend Connection</h3>
              <p className="text-xs text-df-textMuted font-sans">Configure Hugging Face Space & Voice API Endpoint</p>
            </div>
          </div>
          <button 
            onClick={onClose}
            className="p-1.5 rounded-lg text-df-textMuted hover:text-white hover:bg-[#1A1A1A] transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-6 space-y-5 text-sm font-sans">
          {/* Active status card */}
          <div className="p-4 rounded-lg bg-[#141414] border border-[#262626] flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="w-3 h-3 rounded-full bg-emerald-500 animate-pulse shadow-[0_0_10px_#10B981]" />
              <div>
                <p className="text-xs uppercase tracking-wider text-df-textMuted font-semibold">Active Endpoint</p>
                <p className="text-xs font-mono text-white truncate max-w-xs">{currentUrl}</p>
              </div>
            </div>
            <span className="px-2.5 py-1 text-[11px] font-bold uppercase tracking-wider rounded bg-[#222222] text-[#E10600] border border-[#E10600]/30">
              ZeroGPU
            </span>
          </div>

          {/* URL Input */}
          <div className="space-y-2">
            <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-300">
              Custom Space or Backend URL
            </label>
            <div className="relative">
              <input
                type="url"
                value={inputUrl}
                onChange={(e) => setInputUrl(e.target.value)}
                placeholder="https://veeheeh-dream-fitness-voice-coach.hf.space"
                className="w-full px-4 py-3 pl-10 text-sm font-mono bg-[#141414] border border-[#333333] rounded-lg text-white placeholder-zinc-600 focus:outline-none focus:border-[#E10600] focus:ring-1 focus:ring-[#E10600] transition-colors"
              />
              <Globe className="w-4 h-4 text-df-textMuted absolute left-3.5 top-3.5" />
            </div>
            <p className="text-[11px] text-df-textMuted leading-relaxed">
              Supports Hugging Face Space, Google Colab (<code className="text-[#E10600]">.gradio.live</code> or <code className="text-[#E10600]">.ngrok-free.app</code>), or local <code className="text-zinc-300">http://localhost:7860</code>.
            </p>
          </div>

          {/* Optional Hugging Face Access Token */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-300">
                Hugging Face Token <span className="text-[10px] text-zinc-500 font-normal lowercase">(optional)</span>
              </label>
              <span className="text-[10px] text-amber-400 font-medium">Bypasses ZeroGPU Quota</span>
            </div>
            <div className="relative">
              <input
                type="password"
                value={hfToken}
                onChange={(e) => setHfTokenState(e.target.value)}
                placeholder="hf_xxxxxxxxxxxxxxxxxxxxxxxx"
                className="w-full px-4 py-3 pl-10 text-sm font-mono bg-[#141414] border border-[#333333] rounded-lg text-white placeholder-zinc-600 focus:outline-none focus:border-[#E10600] focus:ring-1 focus:ring-[#E10600] transition-colors"
              />
              <Key className="w-4 h-4 text-df-textMuted absolute left-3.5 top-3.5" />
            </div>
            <p className="text-[11px] text-df-textMuted leading-relaxed">
              Authenticate with your personal token from <a href="https://huggingface.co/settings/tokens" target="_blank" rel="noreferrer" className="text-[#E10600] underline">hf.co/settings/tokens</a> for dedicated ZeroGPU quota.
            </p>
          </div>

          {/* Test Status feedback */}
          {testStatus && (
            <div className={`p-3 rounded-lg border text-xs flex items-center gap-2 ${
              testStatus === 'testing' ? 'bg-amber-950/20 border-amber-600/40 text-amber-300' :
              testStatus === 'success' ? 'bg-emerald-950/20 border-emerald-600/40 text-emerald-300' :
              'bg-red-950/20 border-red-600/40 text-red-300'
            }`}>
              {testStatus === 'testing' && <RefreshCw className="w-4 h-4 animate-spin text-amber-400" />}
              {testStatus === 'success' && <CheckCircle2 className="w-4 h-4 text-emerald-400" />}
              {testStatus === 'failed' && <AlertCircle className="w-4 h-4 text-red-400" />}
              <span>{testMessage}</span>
            </div>
          )}

          {savedSuccess && (
            <div className="p-3 rounded-lg bg-emerald-950/30 border border-emerald-600/50 text-emerald-300 text-xs flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4" />
              <span>Settings saved successfully! Active immediately.</span>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-4 border-t border-[#222222] bg-[#0A0A0A]">
          <button
            type="button"
            onClick={handleReset}
            className="text-xs text-df-textMuted hover:text-white underline underline-offset-4 transition-colors"
          >
            Reset Default
          </button>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={handleTest}
              className="px-4 py-2 text-xs font-semibold rounded-lg bg-[#1A1A1A] hover:bg-[#252525] text-zinc-300 border border-[#333333] transition-colors"
            >
              Test Connection
            </button>
            <button
              type="button"
              onClick={handleSave}
              className="px-5 py-2 text-xs font-bold uppercase tracking-wider rounded-lg bg-[#E10600] hover:bg-[#FF1A1A] text-white shadow-crimson-sm transition-all"
            >
              Save & Apply
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

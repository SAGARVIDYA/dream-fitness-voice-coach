import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import ChatWindow from './components/ChatWindow';
import QuotaModal from './components/QuotaModal';
import { SettingsModal } from './components/SettingsModal';
import { COACHES } from './data/coaches';
import { getQuotaState, subscribeQuota, consumeVoiceCredit } from './utils/quota';
import { askCoach } from './services/hfApi';

const CHAT_STORAGE_KEY = 'df_chat_messages_v1';

export default function App() {
  const [activeCoach, setActiveCoach] = useState(() => COACHES[0]); // Kavitha (ta) as default
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [quotaModalOpen, setQuotaModalOpen] = useState(false);
  const [settingsModalOpen, setSettingsModalOpen] = useState(false);
  const [quotaState, setQuotaState] = useState(getQuotaState());
  const [wantVoice, setWantVoice] = useState(true);
  const [isSending, setIsSending] = useState(false);
  const [coolingNotice, setCoolingNotice] = useState(null);

  // Load chat messages from localStorage
  const [messages, setMessages] = useState(() => {
    try {
      const saved = localStorage.getItem(CHAT_STORAGE_KEY);
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  // Subscribe to live quota changes and automatic midnight rollover
  useEffect(() => {
    const unsubscribe = subscribeQuota((newState) => {
      setQuotaState(newState);
      // If quota exhausted, automatically flip to text mode
      if (newState.isExhausted) {
        setWantVoice(false);
      }
    });
    return unsubscribe;
  }, []);

  // Persist messages
  useEffect(() => {
    try {
      localStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(messages));
    } catch (err) {
      console.warn('[App] Failed to save chat messages:', err);
    }
  }, [messages]);

  const handleSendMessage = async (text, speed = 1.0) => {
    if (!text || !text.trim() || isSending) return;

    const userMessage = {
      id: `usr_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`,
      sender: 'user',
      text: text.trim(),
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsSending(true);

    // Determine if we should generate voice (must want voice AND have credits)
    const shouldSynthesize = wantVoice && !quotaState.isExhausted;

    try {
      const response = await askCoach({
        question: text.trim(),
        coach: activeCoach,
        speed: speed || 1.0,
        wantVoice: shouldSynthesize,
      });

      // Deduct credit if voice was successfully delivered
      if (response.isVoice) {
        consumeVoiceCredit();
      }

      // If Space reported GPU cooling, show brief non-intrusive alert
      if (response.gpuCooling) {
        setCoolingNotice('Voice GPU cooling down — instant text response provided.');
        setTimeout(() => setCoolingNotice(null), 8000);
      }

      const coachMessage = {
        id: `cch_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`,
        sender: 'coach',
        coachId: activeCoach.id,
        coachName: activeCoach.name,
        coachRole: activeCoach.role,
        text: response.text,
        audioUrl: response.audioUrl,
        isVoice: response.isVoice,
        isTamil: response.isTamil || activeCoach.lang === 'ta' || /[\u0B80-\u0BFF]/.test(response.text),
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };

      setMessages((prev) => [...prev, coachMessage]);
    } catch (err) {
      console.error('[App] Message dispatch error:', err);
      // Fallback message
      const errMsg = {
        id: `err_${Date.now()}`,
        sender: 'coach',
        coachId: activeCoach.id,
        coachName: activeCoach.name,
        coachRole: activeCoach.role,
        text: 'Stay consistent with your daily workouts and proper nutrition! Reach out anytime for training advice.',
        audioUrl: null,
        isVoice: false,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, errMsg]);
    } finally {
      setIsSending(false);
    }
  };

  const handleClearChat = () => {
    if (window.confirm('Clear your conversation history with the coaches?')) {
      setMessages([]);
      try {
        localStorage.removeItem(CHAT_STORAGE_KEY);
      } catch (_) {}
    }
  };

  return (
    <div className="flex flex-col h-screen bg-[#050505] text-white overflow-hidden font-sans">
      {/* Top Header */}
      <Header
        activeCoach={activeCoach}
        quotaState={quotaState}
        onOpenQuotaModal={() => setQuotaModalOpen(true)}
        onOpenSettings={() => setSettingsModalOpen(true)}
        onToggleSidebar={() => setSidebarOpen((prev) => !prev)}
        onClearChat={handleClearChat}
      />

      {/* Main Body */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left Drawer / Sidebar */}
        <Sidebar
          isOpen={sidebarOpen}
          onClose={() => setSidebarOpen(false)}
          activeCoach={activeCoach}
          onSelectCoach={(coach) => setActiveCoach(coach)}
        />

        {/* Central Chat & Direct TTS Interface */}
        <ChatWindow
          activeCoach={activeCoach}
          onSelectCoach={(coach) => setActiveCoach(coach)}
          messages={messages}
          isSending={isSending}
          onSendMessage={handleSendMessage}
          quotaState={quotaState}
          wantVoice={wantVoice}
          onToggleVoiceMode={() => setWantVoice((v) => !v)}
          coolingNotice={coolingNotice}
        />
      </div>

      {/* Quota & Info Modal */}
      <QuotaModal
        isOpen={quotaModalOpen}
        onClose={() => setQuotaModalOpen(false)}
        quotaState={quotaState}
      />

      {/* Backend Settings Modal */}
      <SettingsModal
        isOpen={settingsModalOpen}
        onClose={() => setSettingsModalOpen(false)}
      />
    </div>
  );
}

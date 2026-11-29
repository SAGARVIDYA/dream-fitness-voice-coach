/**
 * frontend/src/utils/quota.js
 * 
 * Production Daily Voice Quota Management:
 * - 10 Voice replies per user per local calendar day.
 * - Keyed by YYYY-MM-DD in localStorage.
 * - Automatic midnight rollover check every 30s and on every send.
 * - Unlimited Free Text Q&A when voice quota is exhausted.
 */

const STORAGE_KEY = 'df_voice_quota_v1';
export const MAX_DAILY_VOICE_CREDITS = 10;

/**
 * Returns local calendar date string formatted as YYYY-MM-DD.
 */
export function getLocalTodayKey() {
  const d = new Date();
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

/**
 * Calculates remaining hours, minutes, and seconds until next midnight.
 */
export function getTimeUntilMidnight() {
  const now = new Date();
  const midnight = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1, 0, 0, 0, 0);
  const diffMs = Math.max(0, midnight.getTime() - now.getTime());
  
  const totalSeconds = Math.floor(diffMs / 1000);
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;

  const formattedShort = `${hours}h ${String(minutes).padStart(2, '0')}m`;
  const formattedFull = `${hours}h ${String(minutes).padStart(2, '0')}m ${String(seconds).padStart(2, '0')}s`;

  return {
    diffMs,
    hours,
    minutes,
    seconds,
    formattedShort,
    formattedFull,
  };
}

/**
 * Retrieves the current quota state, resetting if date has rolled over.
 */
export function getQuotaState() {
  const todayKey = getLocalTodayKey();
  let data = null;

  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      data = JSON.parse(raw);
    }
  } catch (err) {
    console.warn('[Quota] Failed to parse quota from storage:', err);
  }

  // If no data or date has changed (midnight rollover), reinitialize with full credits
  if (!data || data.date !== todayKey) {
    data = {
      date: todayKey,
      remaining: MAX_DAILY_VOICE_CREDITS,
      used: 0,
    };
    saveQuotaState(data);
  }

  const remaining = Math.max(0, Math.min(MAX_DAILY_VOICE_CREDITS, Number(data.remaining) || 0));
  const used = MAX_DAILY_VOICE_CREDITS - remaining;
  const isExhausted = remaining <= 0;
  const percent = Math.round((remaining / MAX_DAILY_VOICE_CREDITS) * 100);
  const countdown = getTimeUntilMidnight();

  return {
    date: todayKey,
    remaining,
    max: MAX_DAILY_VOICE_CREDITS,
    used,
    percent,
    isExhausted,
    countdown,
  };
}

/**
 * Saves quota record to localStorage and dispatches sync event.
 */
function saveQuotaState(data) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    window.dispatchEvent(new Event('df_quota_updated'));
  } catch (err) {
    console.warn('[Quota] Failed to persist quota:', err);
  }
}

/**
 * Consumes 1 voice credit if available.
 * Returns true if consumed, false if already exhausted.
 */
export function consumeVoiceCredit() {
  const state = getQuotaState();
  if (state.remaining <= 0) {
    return { success: false, state };
  }

  const updated = {
    date: state.date,
    remaining: state.remaining - 1,
    used: state.used + 1,
  };
  saveQuotaState(updated);

  return { success: true, state: getQuotaState() };
}

/**
 * Subscribes a listener to quota updates (timer ticks, consumption, date rollover).
 */
export function subscribeQuota(callback) {
  // Initial callback
  callback(getQuotaState());

  // Interval check every 5 seconds to update live countdown and trigger midnight reset seamlessly
  const interval = setInterval(() => {
    callback(getQuotaState());
  }, 5000);

  const handleCustomEvent = () => callback(getQuotaState());
  const handleStorage = (e) => {
    if (e.key === STORAGE_KEY) {
      callback(getQuotaState());
    }
  };

  window.addEventListener('df_quota_updated', handleCustomEvent);
  window.addEventListener('storage', handleStorage);

  return () => {
    clearInterval(interval);
    window.removeEventListener('df_quota_updated', handleCustomEvent);
    window.removeEventListener('storage', handleStorage);
  };
}

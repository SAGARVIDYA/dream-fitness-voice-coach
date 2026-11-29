/**
 * frontend/src/utils/quota.js
 * 
 * Unlimited Voice Mode for Vercel & Production:
 * - Zero daily cap: users have UNLIMITED high-fidelity voice replies!
 * - Never locks users out or forces text-only mode.
 * - Tracks total voice responses generated for user session telemetry.
 */

const STORAGE_KEY = 'df_voice_stats_v2';

/**
 * Retrieves the current quota / unlimited voice state.
 */
export function getQuotaState() {
  let stats = { totalGenerated: 0, todayGenerated: 0 };
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      stats = JSON.parse(raw);
    }
  } catch (err) {
    console.warn('[Quota] Failed to parse voice stats:', err);
  }

  return {
    isUnlimited: true,
    isExhausted: false,
    remaining: Infinity,
    max: '∞',
    totalGenerated: stats.totalGenerated || 0,
    todayGenerated: stats.todayGenerated || 0,
    label: 'UNLIMITED VOICE',
  };
}

/**
 * Records a voice response (without ever depleting or blocking).
 */
export function consumeVoiceCredit() {
  let stats = { totalGenerated: 0, todayGenerated: 0 };
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      stats = JSON.parse(raw);
    }
    stats.totalGenerated = (stats.totalGenerated || 0) + 1;
    stats.todayGenerated = (stats.todayGenerated || 0) + 1;
    localStorage.setItem(STORAGE_KEY, JSON.stringify(stats));
    window.dispatchEvent(new Event('df_quota_updated'));
  } catch (err) {
    console.warn('[Quota] Failed to update stats:', err);
  }

  return { success: true, state: getQuotaState() };
}

/**
 * Subscribes a listener to quota/voice status updates.
 */
export function subscribeQuota(callback) {
  callback(getQuotaState());

  const handleUpdate = () => callback(getQuotaState());
  window.addEventListener('df_quota_updated', handleUpdate);
  window.addEventListener('storage', handleUpdate);

  return () => {
    window.removeEventListener('df_quota_updated', handleUpdate);
    window.removeEventListener('storage', handleUpdate);
  };
}

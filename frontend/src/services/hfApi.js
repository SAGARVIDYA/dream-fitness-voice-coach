/**
 * frontend/src/services/hfApi.js
 * 
 * Production Client for Hugging Face Space (ZeroGPU) with Gradio 5 SSE protocol
 * and runtime configurable Space URL (with localStorage override for custom endpoints).
 */

import { getLocalCoachReply } from './localCoach';

export const DEFAULT_SPACE_URL = 'https://veeheeh-dream-fitness-voice-coach.hf.space';

export function getSpaceUrl() {
  if (typeof window !== 'undefined') {
    const custom = localStorage.getItem('df_space_url');
    if (custom && custom.trim()) {
      return custom.trim().replace(/\/+$/, '');
    }
  }
  return (import.meta.env.VITE_HF_SPACE_URL || DEFAULT_SPACE_URL).replace(/\/+$/, '');
}

export function setSpaceUrl(url) {
  if (typeof window !== 'undefined') {
    if (!url || !url.trim() || url.trim() === DEFAULT_SPACE_URL) {
      localStorage.removeItem('df_space_url');
    } else {
      localStorage.setItem('df_space_url', url.trim().replace(/\/+$/, ''));
    }
  }
}

export function resetSpaceUrl() {
  if (typeof window !== 'undefined') {
    localStorage.removeItem('df_space_url');
  }
}

/**
 * Resolves a full playable URL from a Gradio 5 file object or string path.
 */
export function resolveAudioUrl(audioObj) {
  if (!audioObj) return null;
  const baseUrl = getSpaceUrl();

  if (typeof audioObj === 'string') {
    if (audioObj.startsWith('http://') || audioObj.startsWith('https://') || audioObj.startsWith('blob:') || audioObj.startsWith('data:')) {
      return audioObj;
    }
    const cleanPath = audioObj.startsWith('/') ? audioObj : `/${audioObj}`;
    return `${baseUrl}${cleanPath}`;
  }

  // Gradio file object: { url, path, orig_name, mime_type }
  if (audioObj.url) {
    if (audioObj.url.startsWith('http://') || audioObj.url.startsWith('https://') || audioObj.url.startsWith('blob:')) {
      return audioObj.url;
    }
    const cleanPath = audioObj.url.startsWith('/') ? audioObj.url : `/${audioObj.url}`;
    return `${baseUrl}${cleanPath}`;
  }

  if (audioObj.path) {
    return `${baseUrl}/gradio_api/file=${encodeURIComponent(audioObj.path)}`;
  }

  return null;
}

/**
 * Calls a Gradio 5 endpoint via modern SSE protocol (/gradio_api/call/{fn_name}).
 */
export async function callGradioEndpoint(fnName, dataArray, timeoutMs = 38000) {
  const baseUrl = getSpaceUrl();
  const postUrl = `${baseUrl}/gradio_api/call/${fnName}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const postRes = await fetch(postUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ data: dataArray }),
      signal: controller.signal,
    });

    if (!postRes.ok) {
      const errText = await postRes.text().catch(() => '');
      throw new Error(`Endpoint ${fnName} returned status ${postRes.status}: ${errText}`);
    }

    const { event_id } = await postRes.json();
    if (!event_id) {
      throw new Error('Gradio did not return an event_id');
    }

    // Connect to SSE stream
    const sseUrl = `${baseUrl}/gradio_api/call/${fnName}/${event_id}`;
    const sseRes = await fetch(sseUrl, { signal: controller.signal });
    if (!sseRes.ok) {
      throw new Error(`SSE stream returned status ${sseRes.status}`);
    }

    const reader = sseRes.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let finalData = null;

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data:')) {
          try {
            const parsed = JSON.parse(line.slice(5).trim());
            finalData = parsed;
          } catch (_) {
            // Non-JSON line or heartbeat
          }
        }
      }
    }

    if (!finalData) {
      throw new Error('SSE stream completed without result data');
    }

    return finalData;
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Strips bracketed coach prefix e.g. "[Kavitha — Coach]: "
 */
export function cleanSpokenText(raw) {
  if (!raw) return '';
  return String(raw).replace(/^\[.*?\]:\s*/, '').trim();
}

/**
 * Primary Voice & Q&A Coach interaction function.
 */
export async function askCoach({ question, coach, speed = 1.0, wantVoice = true }) {
  if (!wantVoice) {
    const local = getLocalCoachReply(question, coach);
    return {
      success: true,
      text: local.text,
      displayText: `[${coach.name} — ${coach.role}]: ${local.text}`,
      audioUrl: null,
      isVoice: false,
      gpuCooling: false,
      source: 'instant_text',
    };
  }

  try {
    console.log(`[HF API] Sending Q&A to Space for coach ${coach.name} (${coach.id}) at ${getSpaceUrl()}...`);
    const result = await callGradioEndpoint('ask_coach', [question.trim(), coach.id, Number(speed) || 1.0], 45000);

    const rawDisplay = result[0] || '';
    const audioObj = result[1];
    const statusMsg = result[2] || '';

    const spokenText = cleanSpokenText(rawDisplay) || question;
    const resolvedUrl = resolveAudioUrl(audioObj);

    return {
      success: true,
      text: spokenText,
      displayText: rawDisplay || `[${coach.name} — ${coach.role}]: ${spokenText}`,
      audioUrl: resolvedUrl,
      isVoice: Boolean(resolvedUrl),
      gpuCooling: false,
      statusMsg,
      source: 'hf_space',
    };
  } catch (err) {
    console.warn('[HF API] Space request failed:', err.message);

    const isGpuCooling = /gpu|quota|cooling|503|504|timeout|abort/i.test(err.message);
    const local = getLocalCoachReply(question, coach);

    return {
      success: true,
      text: local.text,
      displayText: `[${coach.name} — ${coach.role}]: ${local.text}`,
      audioUrl: null,
      isVoice: false,
      gpuCooling: isGpuCooling,
      errorMessage: err.message,
      source: 'local_fallback',
    };
  }
}

/**
 * Direct TTS synthesis helper for arbitrary text.
 */
export async function synthesizeDirect({ text, coach, speed = 1.0 }) {
  try {
    const result = await callGradioEndpoint('synthesize_tts', [text.trim(), coach.id, Number(speed) || 1.0], 45000);
    const audioObj = result[0];
    const statusMsg = result[1] || '';
    const resolvedUrl = resolveAudioUrl(audioObj);

    return {
      success: Boolean(resolvedUrl),
      audioUrl: resolvedUrl,
      statusMsg,
    };
  } catch (err) {
    console.warn('[HF API] Direct synthesis failed:', err.message);
    return {
      success: false,
      audioUrl: null,
      error: err.message,
    };
  }
}

/**
 * Ping test for Space connectivity.
 */
export async function testSpaceConnection(url) {
  const target = (url || getSpaceUrl()).replace(/\/+$/, '');
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 6000);
    const res = await fetch(`${target}/gradio_api/info`, { signal: controller.signal });
    clearTimeout(timer);
    return res.ok;
  } catch (_) {
    // Try root as fallback
    try {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 6000);
      const res = await fetch(`${target}/`, { mode: 'no-cors', signal: controller.signal });
      clearTimeout(timer);
      return true;
    } catch (e2) {
      return false;
    }
  }
}

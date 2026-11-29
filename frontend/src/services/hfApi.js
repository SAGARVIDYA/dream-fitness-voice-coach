/**
 * frontend/src/services/hfApi.js
 * 
 * Production Client for Hugging Face Space (ZeroGPU) with Gradio 5 protocol
 * and graceful fallback to local knowledge base if GPU is cooling down.
 */

import { getLocalCoachReply } from './localCoach';

const DEFAULT_SPACE_URL = 'https://veeheeh-dream-fitness-voice-coach.hf.space';
export const SPACE_URL = (import.meta.env.VITE_HF_SPACE_URL || DEFAULT_SPACE_URL).replace(/\/+$/, '');

/**
 * Resolves a full playable URL from a Gradio 5 file object or string path.
 */
export function resolveAudioUrl(audioObj) {
  if (!audioObj) return null;
  if (typeof audioObj === 'string') {
    if (audioObj.startsWith('http://') || audioObj.startsWith('https://') || audioObj.startsWith('blob:') || audioObj.startsWith('data:')) {
      return audioObj;
    }
    const cleanPath = audioObj.startsWith('/') ? audioObj : `/${audioObj}`;
    return `${SPACE_URL}${cleanPath}`;
  }

  // Gradio file object: { url, path, orig_name, mime_type }
  if (audioObj.url) {
    if (audioObj.url.startsWith('http://') || audioObj.url.startsWith('https://') || audioObj.url.startsWith('blob:')) {
      return audioObj.url;
    }
    const cleanPath = audioObj.url.startsWith('/') ? audioObj.url : `/${audioObj.url}`;
    return `${SPACE_URL}${cleanPath}`;
  }

  if (audioObj.path) {
    return `${SPACE_URL}/gradio_api/file=${encodeURIComponent(audioObj.path)}`;
  }

  return null;
}

/**
 * Calls a Gradio 5 endpoint via modern SSE protocol (/gradio_api/call/{fn_name}).
 */
async function callGradioEndpoint(fnName, dataArray, timeoutMs = 28000) {
  const postUrl = `${SPACE_URL}/gradio_api/call/${fnName}`;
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
      throw new Error('Gradio 5 did not return an event_id');
    }

    // Connect to SSE stream
    const sseUrl = `${SPACE_URL}/gradio_api/call/${fnName}/${event_id}`;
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
 * Strips any bracketed coach prefix e.g. "[Kavitha — Coach]: "
 */
export function cleanSpokenText(raw) {
  if (!raw) return '';
  return String(raw).replace(/^\[.*?\]:\s*/, '').trim();
}

/**
 * Primary Voice & Q&A Coach interaction function.
 * If wantVoice is false, returns immediate text reply without using GPU quota.
 * If Space call fails or ZeroGPU is cooling, gracefully falls back to instant local knowledge base.
 */
export async function askCoach({ question, coach, speed = 1.0, wantVoice = true }) {
  // If user requested text-only (e.g. quota exhausted or toggle off), return instant verified response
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
    console.log(`[HF API] Sending Q&A to Space for coach ${coach.name} (${coach.id})...`);
    // [question, voice_id, speed]
    const result = await callGradioEndpoint('ask_coach', [question.trim(), coach.id, Number(speed) || 1.0], 35000);

    // result format: [displayText, audioFileObj, statusMsg]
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
    console.warn('[HF API] Space request failed or ZeroGPU cooling:', err.message);

    // Check if error is related to ZeroGPU quota / cooling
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
    const result = await callGradioEndpoint('synthesize_tts', [text.trim(), coach.id, Number(speed) || 1.0], 35000);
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

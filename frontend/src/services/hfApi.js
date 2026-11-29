/**
 * frontend/src/services/hfApi.js
 * 
 * Production Client for Hugging Face Space (ZeroGPU) and Cloudflare/Colab/Ngrok Gradio backends.
 * Features:
 * - Multi-layer endpoint calling: tries /ask_coach -> ask_coach -> fn_index 0 -> fn_index 1 -> direct /run/predict.
 * - Rewrites internal localhost / 127.0.0.1 paths to the active backend URL.
 * - Fetches audio as a browser Blob (URL.createObjectURL) to bypass Ngrok/Cloudflare warning screens and CORS stalls.
 * - Surfaces exact backend error messages in chat bubble.
 * - Instant cache invalidation when user updates backend URL in SettingsModal.
 */

import { Client } from '@gradio/client';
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

let cachedClient = null;
let cachedClientUrl = null;

export function setSpaceUrl(url) {
  if (typeof window !== 'undefined') {
    if (!url || !url.trim() || url.trim() === DEFAULT_SPACE_URL) {
      localStorage.removeItem('df_space_url');
    } else {
      localStorage.setItem('df_space_url', url.trim().replace(/\/+$/, ''));
    }
    // Invalidate client cache immediately
    cachedClient = null;
    cachedClientUrl = null;
  }
}

export function resetSpaceUrl() {
  if (typeof window !== 'undefined') {
    localStorage.removeItem('df_space_url');
    cachedClient = null;
    cachedClientUrl = null;
  }
}

/**
 * Resolves a full playable URL from a Gradio file object or string path.
 * Rewrites any 127.0.0.1 / localhost / 0.0.0.0 hosts to the active public baseUrl.
 */
export function resolveAudioUrl(audioObj, baseUrl = getSpaceUrl()) {
  if (!audioObj) return null;
  const cleanBase = baseUrl.replace(/\/+$/, '');

  // 1. Direct string
  if (typeof audioObj === 'string') {
    if (audioObj.startsWith('blob:') || audioObj.startsWith('data:')) {
      return audioObj;
    }
    if (audioObj.startsWith('http://') || audioObj.startsWith('https://')) {
      try {
        const u = new URL(audioObj);
        if (u.hostname === 'localhost' || u.hostname === '127.0.0.1' || u.hostname === '0.0.0.0') {
          return `${cleanBase}${u.pathname}${u.search}`;
        }
      } catch (_) {}
      return audioObj;
    }
    const cleanPath = audioObj.startsWith('/') ? audioObj : `/${audioObj}`;
    if (cleanPath.startsWith('/gradio_api/file=') || cleanPath.startsWith('/file=')) {
      return `${cleanBase}${cleanPath}`;
    }
    return `${cleanBase}/gradio_api/file=${encodeURIComponent(cleanPath)}`;
  }

  // 2. Object with base64 data
  if (audioObj.data && typeof audioObj.data === 'string' && audioObj.data.startsWith('data:')) {
    return audioObj.data;
  }

  // 3. Object with url property
  if (audioObj.url) {
    if (audioObj.url.startsWith('blob:') || audioObj.url.startsWith('data:')) {
      return audioObj.url;
    }
    try {
      const u = new URL(audioObj.url);
      if (u.hostname === 'localhost' || u.hostname === '127.0.0.1' || u.hostname === '0.0.0.0') {
        return `${cleanBase}${u.pathname}${u.search}`;
      }
    } catch (_) {}
    return audioObj.url;
  }

  // 4. Object with path property
  if (audioObj.path) {
    const p = audioObj.path;
    if (p.startsWith('/gradio_api/file=') || p.startsWith('/file=')) {
      return `${cleanBase}${p}`;
    }
    return `${cleanBase}/gradio_api/file=${encodeURIComponent(p)}`;
  }

  return null;
}

/**
 * Fetches raw audio with Ngrok/Cloudflare bypass headers and converts to a browser Blob URL.
 */
export async function fetchAudioAsBlobUrl(rawAudioUrl, baseUrl = getSpaceUrl()) {
  if (!rawAudioUrl) return null;
  if (rawAudioUrl.startsWith('blob:') || rawAudioUrl.startsWith('data:')) {
    return rawAudioUrl;
  }

  const cleanBase = baseUrl.replace(/\/+$/, '');
  let targetUrl = resolveAudioUrl(rawAudioUrl, cleanBase);

  try {
    const res = await fetch(targetUrl, {
      headers: {
        'ngrok-skip-browser-warning': 'true',
        'bypass-tunnel-reminder': 'true',
      },
    });

    if (!res.ok) {
      // Fallback for Gradio 4 where endpoint is /file= instead of /gradio_api/file=
      if (res.status === 404 && targetUrl.includes('/gradio_api/file=')) {
        const altUrl = targetUrl.replace('/gradio_api/file=', '/file=');
        const altRes = await fetch(altUrl, {
          headers: {
            'ngrok-skip-browser-warning': 'true',
            'bypass-tunnel-reminder': 'true',
          },
        });
        if (altRes.ok) {
          const blob = await altRes.blob();
          return URL.createObjectURL(blob);
        }
      }
      console.warn(`[hfApi] Audio fetch status ${res.status} for ${targetUrl}`);
      return targetUrl;
    }

    const blob = await res.blob();
    return URL.createObjectURL(blob);
  } catch (err) {
    console.warn('[hfApi] Error creating audio Blob, using target URL:', err.message);
    return targetUrl;
  }
}

/**
 * Get or connect Gradio Client
 */
async function getGradioClient(baseUrl) {
  if (cachedClient && cachedClientUrl === baseUrl) {
    return cachedClient;
  }

  const options = {};
  if (baseUrl.includes('ngrok') || baseUrl.includes('trycloudflare')) {
    options.headers = {
      'ngrok-skip-browser-warning': 'true',
      'bypass-tunnel-reminder': 'true',
    };
  }

  try {
    const client = await Client.connect(baseUrl, options);
    cachedClient = client;
    cachedClientUrl = baseUrl;
    return client;
  } catch (err) {
    console.warn(`[hfApi] Client.connect to ${baseUrl} failed:`, err.message);
    return null;
  }
}

/**
 * Direct HTTP POST to Gradio /run/predict or /api/predict (Gradio 4 / Cloudflare standard).
 */
async function callDirectPredict(fnIndex, dataArray, baseUrl, timeoutMs = 45000) {
  const cleanBase = baseUrl.replace(/\/+$/, '');
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  const urls = [
    `${cleanBase}/run/predict`,
    `${cleanBase}/api/predict`,
  ];

  try {
    for (const u of urls) {
      try {
        const res = await fetch(u, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'ngrok-skip-browser-warning': 'true',
            'bypass-tunnel-reminder': 'true',
          },
          body: JSON.stringify({
            data: dataArray,
            fn_index: fnIndex,
          }),
          signal: controller.signal,
        });

        if (res.ok) {
          const json = await res.json();
          if (json && json.data) {
            return json.data;
          }
        }
      } catch (_) {}
    }
    return null;
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Direct Gradio 5 SSE fallback (/gradio_api/call/{fn})
 */
async function callGradio5SSE(fnIdentifier, dataArray, baseUrl, timeoutMs = 45000) {
  const cleanBase = baseUrl.replace(/\/+$/, '');
  const postUrl = `${cleanBase}/gradio_api/call/${fnIdentifier}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const postRes = await fetch(postUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'ngrok-skip-browser-warning': 'true',
        'bypass-tunnel-reminder': 'true',
      },
      body: JSON.stringify({ data: dataArray }),
      signal: controller.signal,
    });

    if (!postRes.ok) {
      const errText = await postRes.text().catch(() => '');
      throw new Error(`Endpoint ${fnIdentifier} status ${postRes.status}: ${errText}`);
    }

    const { event_id } = await postRes.json();
    if (!event_id) {
      throw new Error('Gradio did not return an event_id');
    }

    const sseUrl = `${cleanBase}/gradio_api/call/${fnIdentifier}/${event_id}`;
    const sseRes = await fetch(sseUrl, {
      headers: {
        'ngrok-skip-browser-warning': 'true',
        'bypass-tunnel-reminder': 'true',
      },
      signal: controller.signal,
    });

    if (!sseRes.ok) {
      throw new Error(`SSE stream status ${sseRes.status}`);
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
          } catch (_) {}
        }
      }
    }

    if (!finalData) {
      throw new Error('SSE stream completed without response data');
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
 * Attempts @gradio/client -> SSE -> /run/predict with fn_index 0 fallback.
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

  const baseUrl = getSpaceUrl();
  const inputPayload = [question.trim(), coach.id, Number(speed) || 1.0];
  let resultData = null;
  let lastError = null;

  console.log(`[hfApi] Calling Q&A backend at: ${baseUrl}`);

  // Strategy 1: @gradio/client predict with multiple endpoint aliases
  try {
    const client = await getGradioClient(baseUrl);
    if (client) {
      const endpointsToTry = ['/ask_coach', 'ask_coach', 0, 1];
      for (const ep of endpointsToTry) {
        try {
          const res = await client.predict(ep, inputPayload);
          if (res && res.data) {
            resultData = res.data;
            break;
          }
        } catch (e) {
          lastError = e;
        }
      }
    }
  } catch (clientErr) {
    lastError = clientErr;
  }

  // Strategy 2: Direct Gradio 5 SSE (/gradio_api/call/ask_coach or /gradio_api/call/0)
  if (!resultData) {
    for (const fn of ['ask_coach', '0']) {
      try {
        resultData = await callGradio5SSE(fn, inputPayload, baseUrl);
        if (resultData) break;
      } catch (sseErr) {
        lastError = sseErr;
      }
    }
  }

  // Strategy 3: Direct /run/predict with fn_index 0 (Cloudflare tunnel / Gradio 4 standard)
  if (!resultData) {
    try {
      resultData = await callDirectPredict(0, inputPayload, baseUrl);
    } catch (directErr) {
      lastError = directErr;
    }
  }

  // If result received successfully
  if (resultData) {
    const rawDisplay = resultData[0] || '';
    const audioObj = resultData[1];
    const statusMsg = resultData[2] || '';

    const spokenText = cleanSpokenText(rawDisplay) || question;
    const rawAudioUrl = resolveAudioUrl(audioObj, baseUrl);

    // Convert to browser Blob URL for instant autoplay
    const blobUrl = rawAudioUrl ? await fetchAudioAsBlobUrl(rawAudioUrl, baseUrl) : null;

    let backendNotice = null;
    if (!blobUrl && statusMsg && (statusMsg.toLowerCase().includes('error') || statusMsg.toLowerCase().includes('notice') || statusMsg.toLowerCase().includes('fail'))) {
      backendNotice = `⚠️ ${statusMsg}`;
    }

    return {
      success: true,
      text: spokenText,
      displayText: rawDisplay || `[${coach.name} — ${coach.role}]: ${spokenText}`,
      audioUrl: blobUrl,
      isVoice: Boolean(blobUrl),
      gpuCooling: false,
      statusMsg,
      backendError: backendNotice,
      source: 'backend',
    };
  }

  // If ALL strategies failed, surface exact error message
  const errMessage = lastError?.message || 'Could not connect to voice backend';
  console.warn('[hfApi] Backend call failed, using smart local fallback:', errMessage);

  const isGpuCooling = /gpu|quota|cooling|503|504|timeout|abort|overload/i.test(errMessage);
  const local = getLocalCoachReply(question, coach);

  return {
    success: true,
    text: local.text,
    displayText: `[${coach.name} — ${coach.role}]: ${local.text}`,
    audioUrl: null,
    isVoice: false,
    gpuCooling: isGpuCooling,
    backendError: `⚠️ Backend Error: ${errMessage}`,
    source: 'local_fallback',
  };
}

/**
 * Direct TTS synthesis helper.
 */
export async function synthesizeDirect({ text, coach, speed = 1.0 }) {
  const baseUrl = getSpaceUrl();
  const inputPayload = [text.trim(), coach.id, Number(speed) || 1.0];
  let resultData = null;
  let lastError = null;

  // Try @gradio/client
  try {
    const client = await getGradioClient(baseUrl);
    if (client) {
      const endpointsToTry = ['/synthesize_tts', 'synthesize_tts', 2, 3];
      for (const ep of endpointsToTry) {
        try {
          const res = await client.predict(ep, inputPayload);
          if (res && res.data) {
            resultData = res.data;
            break;
          }
        } catch (e) {
          lastError = e;
        }
      }
    }
  } catch (err) {
    lastError = err;
  }

  // Direct SSE
  if (!resultData) {
    for (const fn of ['synthesize_tts', '2']) {
      try {
        resultData = await callGradio5SSE(fn, inputPayload, baseUrl);
        if (resultData) break;
      } catch (e) {
        lastError = e;
      }
    }
  }

  // Direct /run/predict
  if (!resultData) {
    try {
      resultData = await callDirectPredict(2, inputPayload, baseUrl);
    } catch (e) {
      lastError = e;
    }
  }

  if (resultData) {
    const audioObj = resultData[0];
    const statusMsg = resultData[1] || '';
    const rawAudioUrl = resolveAudioUrl(audioObj, baseUrl);
    const blobUrl = rawAudioUrl ? await fetchAudioAsBlobUrl(rawAudioUrl, baseUrl) : null;

    return {
      success: Boolean(blobUrl),
      audioUrl: blobUrl,
      statusMsg,
    };
  }

  return {
    success: false,
    audioUrl: null,
    error: lastError?.message || 'Synthesis failed',
  };
}

/**
 * Test connectivity to any Gradio, HF Space, or Cloudflare/Ngrok URL.
 */
export async function testSpaceConnection(url) {
  const target = (url || getSpaceUrl()).replace(/\/+$/, '');
  const endpoints = ['/gradio_api/info', '/config', '/info', '/'];

  for (const ep of endpoints) {
    try {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 6000);
      const res = await fetch(`${target}${ep}`, {
        headers: {
          'ngrok-skip-browser-warning': 'true',
          'bypass-tunnel-reminder': 'true',
        },
        signal: controller.signal,
      });
      clearTimeout(timer);
      if (res.ok || res.status === 401 || res.status === 403) {
        return true;
      }
    } catch (_) {}
  }

  // Fallback no-cors check
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 6000);
    await fetch(`${target}/`, {
      mode: 'no-cors',
      headers: {
        'ngrok-skip-browser-warning': 'true',
        'bypass-tunnel-reminder': 'true',
      },
      signal: controller.signal,
    });
    clearTimeout(timer);
    return true;
  } catch (_) {
    return false;
  }
}

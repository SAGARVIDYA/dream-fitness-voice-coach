/**
 * frontend/src/services/hfApi.js
 * 
 * Production Client for Hugging Face Space (ZeroGPU) and Cloudflare/Colab/Ngrok Gradio backends.
 * Features:
 * - Uses Gradio 4/5 Queue API (POST /gradio_api/call/<fn> + SSE GET) required by ZeroGPU (@spaces.GPU).
 * - Multi-layer fallback: Queue API -> @gradio/client -> direct /run/predict.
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
    return `${cleanBase}/gradio_api/file=${cleanPath}`;
  }

  // 2. Object with url property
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

  // 3. Object with path property
  if (audioObj.path) {
    const p = audioObj.path.startsWith('/') ? audioObj.path : `/${audioObj.path}`;
    if (p.startsWith('/gradio_api/file=') || p.startsWith('/file=')) {
      return `${cleanBase}${p}`;
    }
    return `${cleanBase}/gradio_api/file=${p}`;
  }

  // 4. Object with base64 data
  if (audioObj.data && typeof audioObj.data === 'string' && audioObj.data.startsWith('data:')) {
    return audioObj.data;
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
 * Primary Gradio 4/5 Queue API:
 * 1. POST ${cleanBase}/gradio_api/call/${endpoint} -> { event_id }
 * 2. GET ${cleanBase}/gradio_api/call/${endpoint}/${event_id} -> SSE stream until event: complete
 * 
 * Required by Hugging Face ZeroGPU (@spaces.GPU) to acquire and release GPU slices dynamically.
 */
export async function callGradioQueueApi(fnIdentifier, dataArray, baseUrl, timeoutMs = 60000) {
  const cleanBase = baseUrl.replace(/\/+$/, '');
  const cleanFn = String(fnIdentifier).replace(/^\/+/, '');
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  const callPrefixes = ['/gradio_api/call', '/call'];
  let eventId = null;
  let activePrefix = '/gradio_api/call';
  let postError = null;

  try {
    for (const prefix of callPrefixes) {
      const postUrl = `${cleanBase}${prefix}/${cleanFn}`;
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

        if (postRes.ok) {
          const resJson = await postRes.json();
          if (resJson && resJson.event_id) {
            eventId = resJson.event_id;
            activePrefix = prefix;
            break;
          }
        } else {
          const errText = await postRes.text().catch(() => '');
          postError = new Error(`Endpoint ${cleanFn} status ${postRes.status}: ${errText}`);
        }
      } catch (err) {
        postError = err;
      }
    }

    if (!eventId) {
      throw postError || new Error(`Gradio queue call to ${cleanFn} failed to obtain event_id`);
    }

    // Connect to SSE stream
    const sseUrl = `${cleanBase}${activePrefix}/${cleanFn}/${eventId}`;
    const sseRes = await fetch(sseUrl, {
      headers: {
        'Accept': 'text/event-stream',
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
    let currentEvent = 'message';
    let finalData = null;
    let streamError = null;

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const rawLine of lines) {
        const line = rawLine.trim();
        if (!line) {
          currentEvent = 'message';
          continue;
        }

        if (line.startsWith('event:')) {
          currentEvent = line.slice(6).trim();
        } else if (line.startsWith('data:')) {
          const dataStr = line.slice(5).trim();
          if (!dataStr || dataStr === 'null') continue;

          try {
            const parsed = JSON.parse(dataStr);
            if (currentEvent === 'complete') {
              finalData = parsed;
              break;
            } else if (currentEvent === 'error') {
              streamError = typeof parsed === 'string' ? parsed : (parsed.message || JSON.stringify(parsed));
            } else if (currentEvent === 'generating') {
              if (Array.isArray(parsed) && parsed.length > 0) {
                finalData = parsed;
              }
            } else if (!finalData && Array.isArray(parsed)) {
              finalData = parsed;
            }
          } catch (_) {
            if (currentEvent === 'error') {
              streamError = dataStr;
            }
          }
        }
      }

      if (currentEvent === 'complete' && finalData) {
        break;
      }
      if (streamError) {
        throw new Error(streamError);
      }
    }

    if (!finalData) {
      throw streamError ? new Error(streamError) : new Error('SSE stream ended without data');
    }

    return finalData;
  } finally {
    clearTimeout(timer);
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
 * Strips bracketed coach prefix e.g. "[Kavitha — Coach]: "
 */
export function cleanSpokenText(raw) {
  if (!raw) return '';
  return String(raw).replace(/^\[.*?\]:\s*/, '').trim();
}

/**
 * Primary Voice & Q&A Coach interaction function.
 * Attempts Queue API (ZeroGPU SSE) -> @gradio/client -> /run/predict.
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

  // Strategy 1: Primary Gradio 4/5 Queue API via SSE (/gradio_api/call/ask_coach)
  try {
    resultData = await callGradioQueueApi('ask_coach', inputPayload, baseUrl);
  } catch (queueErr) {
    lastError = queueErr;
    console.warn('[hfApi] Gradio queue call failed, trying client:', queueErr.message);
  }

  // Strategy 2: @gradio/client predict
  if (!resultData) {
    try {
      const client = await getGradioClient(baseUrl);
      if (client) {
        for (const ep of ['/ask_coach', 'ask_coach']) {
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
  }

  // Strategy 3: Direct /run/predict with fn_index 0 (Cloudflare tunnel / Gradio 4 standard without queue)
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

  // Strategy 1: Primary Gradio 4/5 Queue API via SSE (/gradio_api/call/synthesize_tts)
  try {
    resultData = await callGradioQueueApi('synthesize_tts', inputPayload, baseUrl);
  } catch (queueErr) {
    lastError = queueErr;
    console.warn('[hfApi] Gradio queue synthesis failed, trying client:', queueErr.message);
  }

  // Strategy 2: Try @gradio/client
  if (!resultData) {
    try {
      const client = await getGradioClient(baseUrl);
      if (client) {
        for (const ep of ['/synthesize_tts', 'synthesize_tts']) {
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
  }

  // Strategy 3: Direct /run/predict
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

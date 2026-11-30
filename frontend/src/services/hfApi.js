/**
 * frontend/src/services/hfApi.js
 * 
 * Production Client for Hugging Face Space (ZeroGPU) and Cloudflare/Colab/Ngrok Gradio backends.
 * Features:
 * - Uses Gradio 4/5 Queue API (POST /gradio_api/call/<fn> + SSE GET) required by ZeroGPU (@spaces.GPU).
 * - Multi-layer fallback: @gradio/client -> Queue API SSE -> direct /run/predict.
 * - Rewrites internal localhost / 127.0.0.1 paths to the active backend URL.
 * - Fetches audio as a browser Blob (URL.createObjectURL) to bypass Ngrok/Cloudflare warning screens and CORS stalls.
 * - Surfaces exact backend error messages in chat bubble.
 * - Optional Hugging Face Token support for increased/unlimited ZeroGPU quota.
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

export function getHfToken() {
  if (typeof window !== 'undefined') {
    const custom = localStorage.getItem('df_hf_token');
    if (custom && custom.trim()) {
      return custom.trim();
    }
  }
  return import.meta.env.VITE_HF_TOKEN || '';
}

let cachedClient = null;
let cachedClientUrl = null;
let cachedClientToken = null;

export function setSpaceUrl(url) {
  if (typeof window !== 'undefined') {
    if (!url || !url.trim() || url.trim() === DEFAULT_SPACE_URL) {
      localStorage.removeItem('df_space_url');
    } else {
      localStorage.setItem('df_space_url', url.trim().replace(/\/+$/, ''));
    }
    cachedClient = null;
    cachedClientUrl = null;
    cachedClientToken = null;
  }
}

export function setHfToken(token) {
  if (typeof window !== 'undefined') {
    if (!token || !token.trim()) {
      localStorage.removeItem('df_hf_token');
    } else {
      localStorage.setItem('df_hf_token', token.trim());
    }
    cachedClient = null;
    cachedClientUrl = null;
    cachedClientToken = null;
  }
}

export function resetSpaceUrl() {
  if (typeof window !== 'undefined') {
    localStorage.removeItem('df_space_url');
    cachedClient = null;
    cachedClientUrl = null;
    cachedClientToken = null;
  }
}

/**
 * Converts a data:audio/...;base64,... string or raw base64 string directly into a local browser Blob URL.
 * Guarantees 100% reliable local in-memory audio playback without extra network or CORS hurdles.
 */
export function base64ToBlobUrl(base64DataUrl) {
  if (!base64DataUrl || typeof base64DataUrl !== 'string') return null;
  try {
    let contentType = 'audio/wav';
    let base64Data = base64DataUrl.trim();

    if (base64Data.startsWith('data:')) {
      const match = base64Data.match(/^data:([^;]+);base64,(.+)$/s);
      if (match) {
        contentType = match[1] || 'audio/wav';
        base64Data = match[2].trim();
      } else {
        return null;
      }
    }

    // Clean whitespace/newlines from base64 string
    base64Data = base64Data.replace(/\s/g, '');

    const binaryStr = atob(base64Data);
    const len = binaryStr.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i++) {
      bytes[i] = binaryStr.charCodeAt(i);
    }

    const blob = new Blob([bytes], { type: contentType });
    if (blob.size > 0) {
      const blobUrl = URL.createObjectURL(blob);
      console.log(`[hfApi] Converted Base64 audio into 100% local Blob URL (${blob.size} bytes, type: ${contentType}):`, blobUrl);
      return blobUrl;
    }
  } catch (err) {
    console.warn('[hfApi] Error decoding Base64 audio into local Blob:', err.message);
  }
  return null;
}

/**
 * Searches an array, object, or string to extract Base64 audio data URL (data:audio/...).
 */
export function extractBase64Audio(dataArr) {
  if (!dataArr) return null;

  // 1. Direct string
  if (typeof dataArr === 'string') {
    if (dataArr.startsWith('data:audio/')) return dataArr;
    return null;
  }

  // 2. Array search (e.g. Gradio SSE data array)
  if (Array.isArray(dataArr)) {
    for (const item of dataArr) {
      if (typeof item === 'string' && item.startsWith('data:audio/')) {
        return item;
      }
      if (item && typeof item === 'object') {
        if (typeof item.data === 'string' && item.data.startsWith('data:audio/')) {
          return item.data;
        }
        if (typeof item.url === 'string' && item.url.startsWith('data:audio/')) {
          return item.url;
        }
      }
    }
  }

  // 3. Object search
  if (typeof dataArr === 'object') {
    if (typeof dataArr.data === 'string' && dataArr.data.startsWith('data:audio/')) {
      return dataArr.data;
    }
    if (typeof dataArr.url === 'string' && dataArr.url.startsWith('data:audio/')) {
      return dataArr.url;
    }
  }

  return null;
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
    if (audioObj.startsWith('blob:')) {
      return audioObj;
    }
    if (audioObj.startsWith('data:audio/')) {
      const localBlob = base64ToBlobUrl(audioObj);
      return localBlob || audioObj;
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
  if (audioObj.url && typeof audioObj.url === 'string') {
    if (audioObj.url.startsWith('blob:')) {
      return audioObj.url;
    }
    if (audioObj.url.startsWith('data:audio/')) {
      const localBlob = base64ToBlobUrl(audioObj.url);
      return localBlob || audioObj.url;
    }
    if (audioObj.url.startsWith('http://') || audioObj.url.startsWith('https://')) {
      try {
        const u = new URL(audioObj.url);
        if (u.hostname === 'localhost' || u.hostname === '127.0.0.1' || u.hostname === '0.0.0.0') {
          return `${cleanBase}${u.pathname}${u.search}`;
        }
      } catch (_) {}
      return audioObj.url;
    }
    const cleanUrlPath = audioObj.url.startsWith('/') ? audioObj.url : `/${audioObj.url}`;
    if (cleanUrlPath.startsWith('/gradio_api/file=') || cleanUrlPath.startsWith('/file=')) {
      return `${cleanBase}${cleanUrlPath}`;
    }
    return `${cleanBase}/gradio_api/file=${cleanUrlPath}`;
  }

  // 3. Object with path property
  if (audioObj.path && typeof audioObj.path === 'string') {
    if (audioObj.path.startsWith('blob:')) {
      return audioObj.path;
    }
    if (audioObj.path.startsWith('data:audio/')) {
      const localBlob = base64ToBlobUrl(audioObj.path);
      return localBlob || audioObj.path;
    }
    if (audioObj.path.startsWith('http://') || audioObj.path.startsWith('https://')) {
      try {
        const u = new URL(audioObj.path);
        if (u.hostname === 'localhost' || u.hostname === '127.0.0.1' || u.hostname === '0.0.0.0') {
          return `${cleanBase}${u.pathname}${u.search}`;
        }
      } catch (_) {}
      return audioObj.path;
    }
    const p = audioObj.path.startsWith('/') ? audioObj.path : `/${audioObj.path}`;
    if (p.startsWith('/gradio_api/file=') || p.startsWith('/file=')) {
      return `${cleanBase}${p}`;
    }
    return `${cleanBase}/gradio_api/file=${p}`;
  }

  // 4. Object with base64 data
  if (audioObj.data && typeof audioObj.data === 'string' && audioObj.data.startsWith('data:')) {
    const localBlob = base64ToBlobUrl(audioObj.data);
    return localBlob || audioObj.data;
  }

  return null;
}

/**
 * Fetches raw audio with optional HF Bearer auth and CORS fallback, converting to a browser Blob URL.
 * If blob conversion throws any media exceptions, directly falls back to targetUrl for native HTML5 streaming.
 */
export async function fetchAudioAsBlobUrl(rawAudioUrl, baseUrl = getSpaceUrl()) {
  if (!rawAudioUrl) return null;
  if (rawAudioUrl.startsWith('blob:') || rawAudioUrl.startsWith('data:')) {
    return rawAudioUrl;
  }

  const cleanBase = baseUrl.replace(/\/+$/, '');
  const targetUrl = resolveAudioUrl(rawAudioUrl, cleanBase);
  if (!targetUrl) return null;

  try {
    const hfToken = getHfToken();
    const defaultHeaders = {
      'ngrok-skip-browser-warning': 'true',
      'bypass-tunnel-reminder': 'true',
    };

    let res = null;

    // 1. Try with Authorization Bearer if token is configured
    if (hfToken) {
      try {
        res = await fetch(targetUrl, {
          headers: {
            ...defaultHeaders,
            'Authorization': `Bearer ${hfToken}`,
          },
        });
      } catch (authErr) {
        console.warn('[hfApi] Authenticated audio fetch failed (CORS/network), will retry unauthenticated:', authErr.message);
      }
    }

    // 2. If authenticated fetch wasn't run or failed/blocked, retry unauthenticated
    if (!res || !res.ok) {
      try {
        const retryRes = await fetch(targetUrl, {
          headers: defaultHeaders,
        });
        if (retryRes.ok) {
          res = retryRes;
        } else if (!res) {
          res = retryRes;
        }
      } catch (unauthErr) {
        console.warn('[hfApi] Unauthenticated audio fetch failed:', unauthErr.message);
      }
    }

    // 3. Fallback for Gradio 4 where endpoint is /file= instead of /gradio_api/file=
    if ((!res || res.status === 404) && targetUrl.includes('/gradio_api/file=')) {
      const altUrl = targetUrl.replace('/gradio_api/file=', '/file=');
      try {
        if (hfToken) {
          const altAuthRes = await fetch(altUrl, {
            headers: { ...defaultHeaders, 'Authorization': `Bearer ${hfToken}` },
          });
          if (altAuthRes.ok) res = altAuthRes;
        }
        if (!res || !res.ok) {
          const altUnauthRes = await fetch(altUrl, { headers: defaultHeaders });
          if (altUnauthRes.ok) res = altUnauthRes;
        }
      } catch (_) {}
    }

    if (res && res.ok) {
      const blob = await res.blob();
      if (blob && blob.size > 0) {
        const blobUrl = URL.createObjectURL(blob);
        console.log(`[hfApi] Converted audio to Blob URL (${blob.size} bytes):`, blobUrl);
        return blobUrl;
      }
    }
  } catch (err) {
    console.warn('[hfApi] Audio blob conversion exception, directly using raw URL for native streaming:', err.message);
  }

  console.log('[hfApi] Directly assigning verified raw audio URL for native streaming:', targetUrl);
  return targetUrl;
}

/**
 * Get or connect Gradio Client
 */
async function getGradioClient(baseUrl) {
  const currentToken = getHfToken();
  if (cachedClient && cachedClientUrl === baseUrl && cachedClientToken === currentToken) {
    return cachedClient;
  }

  const options = {};
  if (currentToken) {
    options.hf_token = currentToken;
  }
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
    cachedClientToken = currentToken;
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
  const hfToken = getHfToken();
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  const callPrefixes = ['/gradio_api/call', '/call'];
  let eventId = null;
  let activePrefix = '/gradio_api/call';
  let postError = null;

  const baseHeaders = {
    'Content-Type': 'application/json',
    'ngrok-skip-browser-warning': 'true',
    'bypass-tunnel-reminder': 'true',
  };
  if (hfToken) {
    baseHeaders['Authorization'] = `Bearer ${hfToken}`;
  }

  try {
    for (const prefix of callPrefixes) {
      const postUrl = `${cleanBase}${prefix}/${cleanFn}`;
      try {
        const postRes = await fetch(postUrl, {
          method: 'POST',
          headers: baseHeaders,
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
    const sseHeaders = {
      'Accept': 'text/event-stream',
      'ngrok-skip-browser-warning': 'true',
      'bypass-tunnel-reminder': 'true',
    };
    if (hfToken) {
      sseHeaders['Authorization'] = `Bearer ${hfToken}`;
    }

    const sseRes = await fetch(sseUrl, {
      headers: sseHeaders,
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

    function processLine(rawLine) {
      const line = rawLine.trim();
      if (!line) {
        currentEvent = 'message';
        return;
      }

      if (line.startsWith('event:')) {
        currentEvent = line.slice(6).trim();
        if (currentEvent === 'error' && !streamError) {
          streamError = 'ZeroGPU quota exceeded or server error encountered';
        }
      } else if (line.startsWith('data:')) {
        const dataStr = line.slice(5).trim();

        if (currentEvent === 'error') {
          if (dataStr && dataStr !== 'null') {
            try {
              const parsed = JSON.parse(dataStr);
              streamError = typeof parsed === 'string'
                ? parsed
                : (parsed.message || parsed.title || JSON.stringify(parsed));
            } catch (_) {
              streamError = dataStr;
            }
          } else if (!streamError) {
            streamError = 'ZeroGPU quota exceeded or server error encountered';
          }
          return;
        }

        if (!dataStr || dataStr === 'null') return;

        try {
          const parsed = JSON.parse(dataStr);
          if (currentEvent === 'complete') {
            finalData = parsed;
          } else if (currentEvent === 'generating') {
            if (Array.isArray(parsed) && parsed.length > 0) {
              finalData = parsed;
            }
          } else if (!finalData && Array.isArray(parsed)) {
            finalData = parsed;
          }
        } catch (_) {}
      }
    }

    while (true) {
      const { done, value } = await reader.read();
      if (done) {
        // Flush any remaining buffer so the final data: payload is never dropped
        if (buffer && buffer.trim()) {
          const trailingLines = buffer.split('\n');
          for (const l of trailingLines) {
            processLine(l);
          }
          buffer = '';
        }
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const rawLine of lines) {
        processLine(rawLine);
      }

      if (currentEvent === 'complete' && finalData) {
        break;
      }
      if (streamError) {
        throw new Error(streamError);
      }
    }

    if (streamError) {
      throw new Error(streamError);
    }

    if (!finalData) {
      if (currentEvent === 'error') {
        throw new Error('ZeroGPU quota exceeded or server error encountered');
      }
      throw new Error('ZeroGPU quota exceeded or SSE stream ended without data. Try refreshing or connecting Colab in ⚙️ Settings.');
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
 * Attempts @gradio/client -> Queue API SSE -> /run/predict.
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

  // Strategy 1: @gradio/client predict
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

  // Strategy 2: Primary Gradio 4/5 Queue API via SSE (/gradio_api/call/ask_coach)
  if (!resultData) {
    try {
      resultData = await callGradioQueueApi('ask_coach', inputPayload, baseUrl);
    } catch (queueErr) {
      lastError = queueErr;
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

    console.log('[hfApi] Raw audioObj received from backend:', typeof audioObj, audioObj);
    console.log('[hfApi] audioObj details - url:', audioObj?.url, 'path:', audioObj?.path);

    const spokenText = cleanSpokenText(rawDisplay) || question;

    // Priority 1: Check for direct Base64 audio payload in resultData (eliminates CORS / file fetch completely)
    const b64Data = extractBase64Audio(resultData);
    let finalAudioUrl = b64Data ? base64ToBlobUrl(b64Data) : null;

    // Priority 2: Fallback to resolving and fetching audioObj file URL if Base64 wasn't returned
    if (!finalAudioUrl) {
      const rawAudioUrl = resolveAudioUrl(audioObj, baseUrl);
      const blobUrl = rawAudioUrl ? await fetchAudioAsBlobUrl(rawAudioUrl, baseUrl) : null;
      finalAudioUrl = blobUrl || rawAudioUrl || null;
    }

    let backendNotice = null;
    if (!finalAudioUrl && statusMsg && (statusMsg.toLowerCase().includes('error') || statusMsg.toLowerCase().includes('notice') || statusMsg.toLowerCase().includes('fail'))) {
      backendNotice = `⚠️ ${statusMsg}`;
    }

    return {
      success: true,
      text: spokenText,
      displayText: rawDisplay || `[${coach.name} — ${coach.role}]: ${spokenText}`,
      audioUrl: finalAudioUrl,
      isVoice: Boolean(finalAudioUrl),
      gpuCooling: false,
      statusMsg,
      backendError: backendNotice,
      source: 'backend',
    };
  }

  // If ALL strategies failed, surface exact error message
  const rawMsg = lastError?.message || (typeof lastError === 'string' ? lastError : 'Could not connect to voice backend');
  console.warn('[hfApi] Backend call failed, using smart local fallback:', rawMsg);

  const isGpuCooling = /gpu|quota|cooling|503|504|timeout|abort|overload|exceeded/i.test(rawMsg);
  const local = getLocalCoachReply(question, coach);

  let userFriendlyError = rawMsg;
  if (/quota exceeded/i.test(rawMsg)) {
    userFriendlyError = 'ZeroGPU runs limit reached on Hugging Face. Add an HF Token in ⚙️ Settings or connect Google Colab.';
  }

  return {
    success: true,
    text: local.text,
    displayText: `[${coach.name} — ${coach.role}]: ${local.text}`,
    audioUrl: null,
    isVoice: false,
    gpuCooling: isGpuCooling,
    backendError: `⚠️ Backend Error: ${userFriendlyError}`,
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

  // Strategy 1: Try @gradio/client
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

  // Strategy 2: Primary Gradio 4/5 Queue API via SSE (/gradio_api/call/synthesize_tts)
  if (!resultData) {
    try {
      resultData = await callGradioQueueApi('synthesize_tts', inputPayload, baseUrl);
    } catch (queueErr) {
      lastError = queueErr;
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

    console.log('[hfApi] Direct TTS audioObj received:', typeof audioObj, audioObj);
    console.log('[hfApi] Direct TTS details - url:', audioObj?.url, 'path:', audioObj?.path);

    // Priority 1: Check for direct Base64 audio payload in resultData
    const b64Data = extractBase64Audio(resultData);
    let finalAudioUrl = b64Data ? base64ToBlobUrl(b64Data) : null;

    // Priority 2: Fallback to resolving and fetching audioObj file URL
    if (!finalAudioUrl) {
      const rawAudioUrl = resolveAudioUrl(audioObj, baseUrl);
      const blobUrl = rawAudioUrl ? await fetchAudioAsBlobUrl(rawAudioUrl, baseUrl) : null;
      finalAudioUrl = blobUrl || rawAudioUrl || null;
    }

    return {
      success: Boolean(finalAudioUrl),
      audioUrl: finalAudioUrl,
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

"""
app/main.py - Production FastAPI Speech Microservice for Indic Parler-TTS

Implements an OpenAI-compatible /v1/audio/speech endpoint, /v1/voices registry,
and /health probes supporting high-fidelity 44.1 kHz Indian English & Tamil voices.
"""

import os
import psutil
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.coach import get_coach_response
from app.engine import engine
from app.voices import VoiceProfile, voice_manager

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


# Pydantic Schemas
class SpeechRequest(BaseModel):
    model: str = Field(
        default="indic-parler-tts",
        description="The TTS model to use. Defaults to fine-tuned 'indic-parler-tts'.",
    )
    input: str = Field(
        ...,
        min_length=1,
        max_length=4096,
        description="The text to generate audio for. Supports English and Tamil with auto-numeral expansion.",
        examples=["Start your morning workout with five minutes of deep breathing."],
    )
    voice: str = Field(
        default="mary_en",
        description="The target voice persona. Accepts canonical voice IDs or names (e.g. 'mary', 'thoma', 'kavitha', 'suresh').",
        examples=["mary_en", "kavitha_ta"],
    )
    response_format: str = Field(
        default="wav",
        description="Audio format of the output. Currently supports 'wav' at 44.1 kHz 16-bit PCM.",
    )
    speed: float = Field(
        default=1.0,
        ge=0.5,
        le=2.0,
        description="Speed multiplier for playback cadence. Valid range is 0.5 to 2.0.",
    )


class VoiceResponse(BaseModel):
    id: str
    name: str
    lang: str
    gender: str
    role: str
    style: str
    description: str
    seed: int
    sample_prompt: str
    licence: str


class VoicesListResponse(BaseModel):
    total: int
    voices: List[VoiceResponse]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    device: str
    sampling_rate: int
    voices_count: int
    memory_rss_mb: float
    cache_entries_count: int
    quantized: bool


class CoachAskRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="The fitness or gym question for the coach.",
        examples=["How do I build bigger chest muscles?"],
    )
    voice: str = Field(
        default="kavitha_ta",
        description="The coach persona to ask (e.g. 'kavitha_ta', 'mary_en', 'aakash_en').",
        examples=["kavitha_ta", "thoma_en"],
    )
    speed: float = Field(
        default=1.0,
        ge=0.5,
        le=2.0,
        description="Speed multiplier for playback cadence.",
    )


class CoachAskResponse(BaseModel):
    question: str
    answer: str
    voice: str
    coach_name: str
    role: str
    lang: str


# Default Gym UI presets for startup pre-warming
PRESET_CUES = [
    {
        "voice": "aakash_en",
        "text": "Sprint in 3, 2, 1! Drive your knees high, pump your arms, and leave everything on the floor!",
        "speed": 1.00,
    },
    {
        "voice": "thoma_en",
        "text": "Set 3 of barbell squats. Feet shoulder-width apart, brace your core, and push through your heels for 8 solid reps!",
        "speed": 1.00,
    },
    {
        "voice": "kavitha_ta",
        "text": "வாங்க ஆரம்பிக்கலாம்! இன்னும் 30 விநாடிகள் வேகமா ஓடுங்க! உங்க முழங்கால்களை உயர்த்தி மூச்சு விடுங்க, நிக்காதீங்க!",
        "speed": 1.00,
    },
    {
        "voice": "suresh_ta",
        "text": "Super warm up ready! Core-ah tight-ah vechitu, fast pacing maintain pannunga! Don't give up!",
        "speed": 1.00,
    },
    {
        "voice": "meera_en",
        "text": "Bring your heart rate down. Deep breath in through your nose for four counts, hold, and exhale slowly.",
        "speed": 1.00,
    },
]


async def warmup_presets():
    """Background startup task: pre-warms SHA-256 cache with default Gym UI presets."""
    print("[FastAPI] Background preset pre-warming initiated...")
    for idx, preset in enumerate(PRESET_CUES, 1):
        try:
            await engine.synthesize_async(
                text=preset["text"],
                voice_id=preset["voice"],
                speed=preset["speed"],
                normalize=True,
            )
            print(f"  [Warmup {idx}/{len(PRESET_CUES)}] Pre-warmed {preset['voice']}")
        except Exception as e:
            print(f"  [Warmup {idx}/{len(PRESET_CUES)}] Failed for {preset['voice']}: {e}")
    print(f"[FastAPI] Preset pre-warming finished! Cache pool: {engine.get_cache_count()} entries ready.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle hook: initializes persistent engine or keeps server ultra-lean in lazy mode."""
    lazy = os.environ.get("LAZY_LOAD", "1").lower() in ("1", "true", "yes")
    if not lazy:
        try:
            print("[FastAPI] Loading and quantizing Parler-TTS model into persistent memory...")
            engine.load_model(quantize=True)
            asyncio.create_task(warmup_presets())
        except Exception as e:
            print(f"[FastAPI] Notice: In-process load deferred ({e}). Running in ultra-lean mode.")
    else:
        print("[FastAPI] Ultra-lean mode active (~80 MB RAM). Server ready instantly.")
    yield


app = FastAPI(
    title="Indic Parler-TTS Speech Microservice",
    description="High-fidelity 44.1 kHz text-to-speech API supporting 10 curated Indian English and Tamil voices for fitness and wellness coaching.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files mounting
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", tags=["UI"])
async def root(request: Request):
    """
    Root endpoint: Serves the interactive Gym & Fitness Voice Studio UI.
    If requested with Accept: application/json (pure API consumers), returns service metadata.
    """
    accept = request.headers.get("accept", "")
    if "application/json" in accept and "text/html" not in accept:
        return {
            "service": "Indic Parler-TTS Speech API",
            "version": "1.0.0",
            "docs_url": "/docs",
            "voices_url": "/v1/voices",
            "health_url": "/health",
            "speech_endpoint": "/v1/audio/speech",
        }

    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path, media_type="text/html")

    return {
        "service": "Indic Parler-TTS Speech API",
        "version": "1.0.0",
        "docs_url": "/docs",
        "voices_url": "/v1/voices",
        "health_url": "/health",
        "speech_endpoint": "/v1/audio/speech",
    }


@app.get("/v1/info", tags=["Info"])
async def info():
    """Service metadata information endpoint."""
    return {
        "service": "Indic Parler-TTS Speech API",
        "version": "1.0.0",
        "docs_url": "/docs",
        "voices_url": "/v1/voices",
        "health_url": "/health",
        "speech_endpoint": "/v1/audio/speech",
    }


@app.get("/health", response_model=HealthResponse, tags=["Monitoring"])
async def health():
    """Liveness and readiness health probe."""
    p = psutil.Process()
    rss_mb = round(p.memory_info().rss / (1024 * 1024), 2)
    return HealthResponse(
        status="healthy",
        model_loaded=engine.is_loaded,
        device=str(engine.device),
        sampling_rate=engine.sampling_rate,
        voices_count=len(voice_manager.list_voices()),
        memory_rss_mb=rss_mb,
        cache_entries_count=engine.get_cache_count(),
        quantized=engine.is_quantized,
    )


@app.get("/v1/voices", response_model=VoicesListResponse, tags=["Voices"])
async def list_voices(lang: Optional[str] = Query(None, description="Optional language filter ('en' or 'ta')")):
    """Returns all 10 curated voice personas with role and acoustic metadata."""
    voices = voice_manager.list_voices()
    if lang:
        target_lang = lang.strip().lower()
        voices = [v for v in voices if v.lang.lower() == target_lang]

    return VoicesListResponse(
        total=len(voices),
        voices=[VoiceResponse(**v.__dict__) for v in voices],
    )


@app.get("/v1/voices/{voice_id}", response_model=VoiceResponse, tags=["Voices"])
async def get_voice(voice_id: str):
    """Retrieves profile details for a specific voice by ID or name."""
    vp = voice_manager.get_voice(voice_id)
    if not vp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Voice '{voice_id}' not found. Available voices: {[v.id for v in voice_manager.list_voices()]}",
        )
    return VoiceResponse(**vp.__dict__)


@app.post(
    "/v1/coach/ask",
    response_model=CoachAskResponse,
    tags=["Coach"],
    summary="Ask a gym coach for bilingual fitness advice",
    response_description="Authentic tailored fitness advice in English or Tamil matching coach persona",
)
async def ask_coach(request: CoachAskRequest):
    """
    Accepts a user fitness inquiry and target coach persona.
    Returns tailored coaching advice in English or Tamil for workouts, diet, fat loss,
    muscle building, recovery, and Anna Nagar gym information.
    """
    if not request.question.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Question cannot be empty or whitespace.",
        )

    vp = voice_manager.get_voice(request.voice)
    if not vp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid coach voice '{request.voice}'. Available voices: {[v.id for v in voice_manager.list_voices()]}",
        )

    answer = get_coach_response(
        question=request.question,
        voice_id=vp.id,
        lang=vp.lang,
        coach_name=vp.name,
    )

    return CoachAskResponse(
        question=request.question.strip(),
        answer=answer,
        voice=vp.id,
        coach_name=vp.name,
        role=vp.role,
        lang=vp.lang,
    )


@app.post(
    "/v1/audio/speech",
    tags=["Speech"],
    summary="Generate speech from text (OpenAI-compatible)",
    response_description="44.1 kHz 16-bit PCM WAV audio stream",
)
async def generate_speech(request: SpeechRequest):
    """
    Synthesizes speech audio from input text using the specified voice persona.
    Supports automatic numeral expansion, sentence chunking, and streaming audio response.
    """
    if not request.input.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Input text cannot be empty or whitespace.",
        )

    # Validate voice existence if specified
    vp = voice_manager.get_voice(request.voice)
    if not vp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid voice '{request.voice}'. Available voices: {[v.id for v in voice_manager.list_voices()]}",
        )

    try:
        synth_res = await engine.synthesize_async(
            text=request.input,
            voice_id=vp.id,
            speed=request.speed,
            normalize=True,
        )
        if len(synth_res) == 4:
            wav_bytes, duration_s, rtf, is_hit = synth_res
        else:
            wav_bytes, duration_s, rtf = synth_res[0], synth_res[1], synth_res[2]
            is_hit = False

        headers = {
            "Content-Disposition": f'inline; filename="speech_{vp.id}.wav"',
            "X-Voice-ID": vp.id,
            "X-Voice-Name": vp.name,
            "X-Language": vp.lang,
            "X-Audio-Duration": str(duration_s),
            "X-RTF": str(rtf),
            "X-Sample-Rate": str(engine.sampling_rate),
            "X-Cache": "HIT" if is_hit else "MISS",
        }

        return Response(content=wav_bytes, media_type="audio/wav", headers=headers)

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"TTS synthesis failure: {str(exc)}",
        )

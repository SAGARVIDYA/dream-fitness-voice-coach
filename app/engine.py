"""
app/engine.py - Production Parler-TTS Inference Engine (Persistent GPU/INT8 + Cache)

Features:
- Persistent in-process singleton engine with direct GPU/CPU model caching.
- Eliminates cold subprocess overhead and repeated model re-initializations on every query.
- Native bfloat16 / float16 on CUDA (Google Colab T4 / HF ZeroGPU) for ultra-fast generation.
- Optional dynamic INT8 quantization on CPU.
- SHA-256 audio disk caching in outputs/tts_cache/ for instant (<20ms) hits.
- Concurrency serialized via asyncio.Lock().
- Subprocess worker kept only as an optional fallback via USE_SUBPROCESS_WORKER=1.
"""

import os, sys
os.environ["USE_TF"] = "0"
os.environ["USE_JAX"] = "0"
os.environ["USE_TORCH"] = "1"
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")
_cpu_threads = str(min(os.cpu_count() or 4, 8))
os.environ["OPENBLAS_NUM_THREADS"] = _cpu_threads
os.environ["MKL_NUM_THREADS"] = _cpu_threads
os.environ["OMP_NUM_THREADS"] = _cpu_threads

import asyncio
import gc
import hashlib
import io
import json
import sys
import time
import traceback
from typing import Optional, Tuple

import numpy as np
import soundfile as sf
import torch

from app.text_norm import chunk_text, normalize_text
from app.voices import VoiceProfile, voice_manager


def resolve_model_path(model_path: Optional[str] = None) -> str:
    """Resolves local fine-tuned model path (best_model) or falls back to Hugging Face Hub if local folder does not exist."""
    candidate = model_path or os.environ.get("MODEL_PATH") or os.environ.get("MODEL_DIR")
    if candidate:
        if os.path.isdir(candidate):
            return candidate
        if "/" in candidate and not candidate.startswith("outputs/"):
            return candidate

    # Check known local directories where fine-tuned models are stored
    for loc in ["outputs/best_model", "best_model", "../outputs/best_model"]:
        if os.path.isdir(loc):
            return loc

    return os.environ.get("TTS_MODEL_ID", "ai4bharat/indic-parler-tts")


class TTSEngine:
    """Persistent inference engine for fine-tuned Indic Parler-TTS with in-process GPU caching."""

    def __init__(self, model_path: Optional[str] = None, cache_dir: Optional[str] = None):
        self.model_path = resolve_model_path(model_path)
        if cache_dir is None:
            cache_dir = os.environ.get("TTS_CACHE_DIR", "outputs/tts_cache")

        self.cache_dir = cache_dir
        os.makedirs(self.cache_dir, exist_ok=True)

        self.device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
        self.sampling_rate = 44100
        self.is_loaded = False
        self.is_quantized = False
        self.model = None
        self.desc_tokenizer = None
        self.prompt_tokenizer = None
        self._lock: Optional[asyncio.Lock] = None

    @property
    def lock(self) -> asyncio.Lock:
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock

    def get_cache_key(self, voice_id: str, clean_text: str, speed: float) -> str:
        """Computes deterministic SHA-256 fingerprint for caching."""
        key_str = f"{voice_id}|{clean_text.strip()}|{speed:.2f}"
        return hashlib.sha256(key_str.encode("utf-8")).hexdigest()

    def get_cache_count(self) -> int:
        """Returns total number of cached audio files."""
        if not os.path.exists(self.cache_dir):
            return 0
        return len([f for f in os.listdir(self.cache_dir) if f.endswith(".wav")])

    def load_model(self, quantize: bool = True):
        """Loads model directly into memory/GPU as a persistent cached singleton."""
        if self.is_loaded:
            return

        # Dynamically verify CUDA availability
        self.device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
        print(f"[TTSEngine] Initializing model on device '{self.device}'...")

        if self.device.type == "cpu":
            num_threads = max(4, (os.cpu_count() or 4) // 2)
            torch.set_num_threads(num_threads)
            print(f"[TTSEngine] Setting CPU threads to {num_threads} (logical cores: {os.cpu_count()}).")

        from parler_tts import ParlerTTSForConditionalGeneration
        from transformers import AutoTokenizer

        hf_token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")

        # Select optimal precision: bfloat16/float16 on GPU for maximum speed & lean VRAM
        if self.device.type == "cuda":
            try:
                dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
            except Exception:
                dtype = torch.float16
        else:
            dtype = torch.bfloat16

        model_kwargs = {
            "torch_dtype": dtype,
            "low_cpu_mem_usage": True,
        }
        if hf_token:
            model_kwargs["token"] = hf_token
        if os.path.isdir(self.model_path):
            model_kwargs["use_safetensors"] = False

        print(f"[TTSEngine] Loading weights from '{self.model_path}' (dtype={dtype})...")
        try:
            self.model = ParlerTTSForConditionalGeneration.from_pretrained(
                self.model_path,
                **model_kwargs,
            )
        except Exception as e1:
            print(f"[TTSEngine] Initial load failed: {e1}. Retrying without use_safetensors...")
            model_kwargs.pop("use_safetensors", None)
            try:
                self.model = ParlerTTSForConditionalGeneration.from_pretrained(
                    self.model_path,
                    **model_kwargs,
                )
            except Exception as e2:
                traceback.print_exc()
                raise RuntimeError(f"Failed to load ParlerTTS model from '{self.model_path}': {e2}")

        self.model.to(self.device)
        self.model.eval()

        self.sampling_rate = getattr(self.model.config, "sampling_rate", 44100)

        # Apply in-place INT8 dynamic quantization ONLY on CPU
        if quantize and self.device.type == "cpu":
            print("[TTSEngine] Applying in-place INT8 dynamic quantization to decoder on CPU...")
            try:
                torch.ao.quantization.quantize_dynamic(
                    self.model.decoder,
                    {torch.nn.Linear},
                    dtype=torch.qint8,
                    inplace=True,
                )
                self.is_quantized = True
                gc.collect()
                print("[TTSEngine] Decoder dynamic INT8 quantization completed successfully!")
            except Exception as q_err:
                print(f"[TTSEngine] Quantization skipped: {q_err}")

        # Load tokenizers
        if os.path.isdir(self.model_path):
            desc_tok_candidates = [
                os.path.join(self.model_path, "desc_tokenizer"),
                "outputs/desc_tokenizer",
                "desc_tokenizer",
            ]
            desc_tok_path = next((p for p in desc_tok_candidates if os.path.isdir(p)), "google/flan-t5-large")

            indic_tok_candidates = [
                self.model_path,
                os.path.join(self.model_path, "indic_tokenizer"),
                "outputs/indic_tokenizer",
                "indic_tokenizer",
            ]
            indic_tok_path = next(
                (p for p in indic_tok_candidates if os.path.exists(os.path.join(p, "tokenizer.json")) or os.path.exists(os.path.join(p, "tokenizer.model"))),
                self.model_path,
            )
        else:
            desc_tok_path = "outputs/desc_tokenizer" if os.path.isdir("outputs/desc_tokenizer") else ("desc_tokenizer" if os.path.isdir("desc_tokenizer") else "google/flan-t5-large")
            indic_tok_path = "outputs/indic_tokenizer" if os.path.isdir("outputs/indic_tokenizer") else ("indic_tokenizer" if os.path.isdir("indic_tokenizer") else self.model_path)

        tok_kwargs = {"token": hf_token} if hf_token else {}
        print(f"[TTSEngine] Loading tokenizers (desc={desc_tok_path}, indic={indic_tok_path})...")
        try:
            self.desc_tokenizer = AutoTokenizer.from_pretrained(desc_tok_path, use_fast=False, **tok_kwargs)
        except Exception:
            self.desc_tokenizer = AutoTokenizer.from_pretrained(desc_tok_path, **tok_kwargs)

        try:
            self.prompt_tokenizer = AutoTokenizer.from_pretrained(indic_tok_path, use_fast=False, legacy=True, **tok_kwargs)
        except Exception:
            self.prompt_tokenizer = AutoTokenizer.from_pretrained(indic_tok_path, legacy=True, **tok_kwargs)

        self.is_loaded = True
        print(f"[TTSEngine] Model initialization complete on {self.device}! Sampling rate: {self.sampling_rate} Hz")

    def synthesize(
        self,
        text: str,
        voice_id: Optional[str] = None,
        speed: float = 1.0,
        normalize: bool = True,
        max_words_per_chunk: int = 24,
    ) -> Tuple[bytes, float, float, bool]:
        """
        Synthesizes text into 44.1 kHz PCM_16 WAV bytes using cached in-process GPU model or disk cache.

        Returns:
            wav_bytes (bytes): Binary WAV data.
            duration_s (float): Total audio duration in seconds.
            rtf (float): Real-Time Factor (latency / duration).
            is_hit (bool): True if served from SHA-256 cache, False if newly synthesized.
        """
        t_start = time.time()

        # 1. Resolve voice profile
        vp: VoiceProfile = voice_manager.resolve_voice(voice_id, text=text)

        # 2. Text Normalization
        clean_text = normalize_text(text, lang=vp.lang) if normalize else text.strip()

        # 3. Check SHA-256 Disk Cache
        candidate_keys = [
            hashlib.sha256(f"{vp.id}|{clean_text.strip()}|{speed:.2f}".encode("utf-8")).hexdigest(),
            hashlib.sha256(f"{vp.id}:{clean_text.strip()}:{speed:.2f}".encode("utf-8")).hexdigest(),
        ]
        if abs(speed - 1.0) > 0.01:
            candidate_keys.append(hashlib.sha256(f"{vp.id}|{clean_text.strip()}|1.00".encode("utf-8")).hexdigest())
            candidate_keys.append(hashlib.sha256(f"{vp.id}:{clean_text.strip()}:1.00".encode("utf-8")).hexdigest())

        for c_key in candidate_keys:
            cache_wav = os.path.join(self.cache_dir, f"{c_key}.wav")
            cache_meta = os.path.join(self.cache_dir, f"{c_key}.json")
            if os.path.exists(cache_wav) and os.path.exists(cache_meta):
                try:
                    with open(cache_wav, "rb") as f:
                        wav_bytes = f.read()
                    with open(cache_meta, "r", encoding="utf-8") as f:
                        meta = json.load(f)
                    duration_s = float(meta.get("duration_s", 0.0))
                    rtf = round((time.time() - t_start) / duration_s, 3) if duration_s > 0 else 0.0
                    return wav_bytes, duration_s, rtf, True
                except Exception as e:
                    print(f"[TTSEngine] Cache read error for {c_key}: {e}")

        cache_key = candidate_keys[0]
        cache_wav = os.path.join(self.cache_dir, f"{cache_key}.wav")
        cache_meta = os.path.join(self.cache_dir, f"{cache_key}.json")

        # 4. Check if subprocess worker is explicitly requested via environment variable
        use_subprocess = os.environ.get("USE_SUBPROCESS_WORKER", "").lower() in ("1", "true", "yes")
        if use_subprocess:
            import subprocess
            temp_out = os.path.join(self.cache_dir, f"temp_{cache_key}.wav")
            cmd = [
                sys.executable,
                "-m",
                "app.synth_worker",
                "--text",
                clean_text,
                "--voice",
                vp.id,
                "--speed",
                str(speed),
                "--threads",
                str(min(os.cpu_count() or 4, 8)),
                "--max_words_per_chunk",
                str(max_words_per_chunk),
                "--model_path",
                self.model_path,
                "--out",
                temp_out,
            ]
            print(f"[TTSEngine] Delegating to synth_worker subprocess for voice {vp.id} (USE_SUBPROCESS_WORKER enabled)...")
            sub_env = os.environ.copy()
            sub_env["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"
            res = subprocess.run(cmd, env=sub_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if res.returncode != 0 or not os.path.exists(temp_out):
                raw_err = (res.stderr or res.stdout or "").strip()
                err_lines = raw_err.splitlines()
                last_err = "\n".join(err_lines[-15:]) if len(err_lines) > 15 else raw_err
                raise RuntimeError(f"Subprocess worker synthesis failed (code {res.returncode}): {last_err}")

            with open(temp_out, "rb") as f:
                wav_bytes = f.read()

            with open(cache_wav, "wb") as f:
                f.write(wav_bytes)

            try:
                info = sf.info(cache_wav)
                duration_s = round(info.duration, 2)
            except Exception:
                duration_s = round(len(wav_bytes) / (2 * self.sampling_rate), 2)

            with open(cache_meta, "w", encoding="utf-8") as f:
                json.dump({"duration_s": duration_s, "voice": vp.id}, f)

            try:
                if os.path.exists(temp_out):
                    os.remove(temp_out)
            except OSError:
                pass

            rtf = round((time.time() - t_start) / duration_s, 3) if duration_s > 0 else 0.0
            return wav_bytes, duration_s, rtf, False

        # 5. Direct In-Process GPU / Memory Synthesis
        if not self.is_loaded:
            print(f"[TTSEngine] Loading model directly into process memory on {self.device}...")
            self.load_model()

        try:
            # 6. Sentence Chunking
            chunks = chunk_text(clean_text, max_words=max_words_per_chunk)
            if not chunks:
                chunks = [clean_text]

            # 7. Build Description Prompt with Cadence Adjustment
            desc = vp.description
            if speed > 1.15:
                desc = desc + " Delivered at a brisk, energetic pace."
            elif speed < 0.85:
                desc = desc + " Delivered at a slow, deliberate pace."

            d_enc = self.desc_tokenizer(desc, return_tensors="pt").to(self.device)

            # 8. Synthesize Chunks Sequentially
            audio_segments = []
            silence_padding = np.zeros(int(0.18 * self.sampling_rate), dtype=np.float32)
            trailing_padding = np.zeros(int(0.25 * self.sampling_rate), dtype=np.float32)

            for chunk_idx, chunk in enumerate(chunks):
                p_enc = self.prompt_tokenizer(chunk, return_tensors="pt").to(self.device)

                if vp.seed:
                    torch.manual_seed(vp.seed + chunk_idx)

                with torch.inference_mode():
                    gen = self.model.generate(
                        input_ids=d_enc.input_ids,
                        attention_mask=d_enc.attention_mask,
                        prompt_input_ids=p_enc.input_ids,
                        prompt_attention_mask=p_enc.attention_mask,
                        do_sample=True,
                        temperature=0.7,
                        min_new_tokens=32,
                        max_new_tokens=2048,
                        pad_token_id=1024,
                        eos_token_id=1024,
                    )

                segment = gen.to(torch.float32).cpu().numpy().squeeze().astype(np.float32)
                if segment.ndim > 1:
                    segment = segment.flatten()

                # Retry short hallucinated segments
                seg_duration = len(segment) / float(self.sampling_rate)
                if seg_duration < 0.4 and len(chunk.strip()) > 10:
                    print(f"[TTSEngine] Warning: Short segment ({seg_duration:.2f}s). Retrying with temperature=1.0...")
                    with torch.inference_mode():
                        gen_retry = self.model.generate(
                            input_ids=d_enc.input_ids,
                            attention_mask=d_enc.attention_mask,
                            prompt_input_ids=p_enc.input_ids,
                            prompt_attention_mask=p_enc.attention_mask,
                            do_sample=True,
                            temperature=1.0,
                            min_new_tokens=48,
                            max_new_tokens=2048,
                            pad_token_id=1024,
                            eos_token_id=1024,
                        )
                    retry_seg = gen_retry.to(torch.float32).cpu().numpy().squeeze().astype(np.float32)
                    if retry_seg.ndim > 1:
                        retry_seg = retry_seg.flatten()
                    if len(retry_seg) > len(segment):
                        segment = retry_seg
                    del gen_retry

                audio_segments.append(segment)
                if chunk_idx < len(chunks) - 1:
                    audio_segments.append(silence_padding)

                del gen, p_enc

            # Append trailing padding so end is not clipped
            audio_segments.append(trailing_padding)

            # 9. Concatenate & Serialize Audio
            full_audio = np.concatenate(audio_segments) if len(audio_segments) > 1 else audio_segments[0]
            duration_s = float(len(full_audio)) / float(self.sampling_rate)
            latency_s = time.time() - t_start
            rtf = latency_s / duration_s if duration_s > 0 else 0.0

            buffer = io.BytesIO()
            sf.write(buffer, full_audio, self.sampling_rate, format="WAV", subtype="PCM_16")
            wav_bytes = buffer.getvalue()

            # 10. Save to SHA-256 Cache
            try:
                with open(cache_wav, "wb") as f:
                    f.write(wav_bytes)
                with open(cache_meta, "w", encoding="utf-8") as f:
                    json.dump({
                        "duration_s": round(duration_s, 2),
                        "rtf": round(rtf, 2),
                        "sampling_rate": self.sampling_rate,
                        "voice_id": vp.id,
                        "clean_text": clean_text,
                        "speed": speed,
                        "created_at": time.time(),
                    }, f, indent=2)
            except Exception as e:
                print(f"[TTSEngine] Cache write error for {cache_key}: {e}")

            del d_enc
            gc.collect()

            return wav_bytes, round(duration_s, 2), round(rtf, 2), False

        except Exception as e:
            traceback.print_exc()
            raise RuntimeError(f"Direct TTS generation failed on {self.device}: {str(e)}")

    async def synthesize_async(
        self,
        text: str,
        voice_id: Optional[str] = None,
        speed: float = 1.0,
        normalize: bool = True,
        max_words_per_chunk: int = 12,
    ) -> Tuple[bytes, float, float, bool]:
        """Asynchronous execution wrapped with asyncio.Lock for serialized processing."""
        async with self.lock:
            return await asyncio.to_thread(
                self.synthesize,
                text=text,
                voice_id=voice_id,
                speed=speed,
                normalize=normalize,
                max_words_per_chunk=max_words_per_chunk,
            )


# Global Engine Singleton
engine = TTSEngine()

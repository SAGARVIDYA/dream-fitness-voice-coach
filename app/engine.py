"""
app/engine.py - Production Parler-TTS Inference Engine (Persistent INT8 + Cache)

Features:
- Persistent CPU engine with in-place INT8 dynamic quantization for decoder linear layers.
- Fast autoregressive inference (eliminates cold subprocess and repeated disk reads).
- SHA-256 audio disk caching in outputs/tts_cache/ for instant (<20ms) hits.
- Concurrency serialized via asyncio.Lock().
"""

import os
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
import os
import sys
import time
from typing import Optional, Tuple

import numpy as np
import soundfile as sf
import torch

from app.text_norm import chunk_text, normalize_text
from app.voices import VoiceProfile, voice_manager


def resolve_model_path(model_path: Optional[str] = None) -> str:
    """Resolves local model path or falls back to Hugging Face Hub if local folder does not exist."""
    path = model_path or os.environ.get("MODEL_PATH") or os.environ.get("MODEL_DIR") or "outputs/best_model"
    if not os.path.isdir(path):
        if path == "outputs/best_model" or not ("/" in path and not path.startswith("outputs/")):
            return os.environ.get("TTS_MODEL_ID", "ai4bharat/indic-parler-tts")
    return path


class TTSEngine:
    """Persistent inference engine for fine-tuned Indic Parler-TTS with dynamic INT8 quantization."""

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
        """Loads model into memory and applies in-place INT8 dynamic quantization."""
        if self.is_loaded:
            return

        # Optimize CPU intra-op thread count
        num_threads = max(4, (os.cpu_count() or 4) // 2)
        torch.set_num_threads(num_threads)
        print(f"[TTSEngine] Setting CPU threads to {num_threads} (logical cores: {os.cpu_count()}).")

        print(f"[TTSEngine] Loading model from '{self.model_path}' on device '{self.device}'...")
        from parler_tts import ParlerTTSForConditionalGeneration
        from transformers import AutoTokenizer

        hf_token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")

        model_kwargs = {
            "torch_dtype": torch.bfloat16,
            "low_cpu_mem_usage": True,
        }
        if hf_token:
            model_kwargs["token"] = hf_token
        if os.path.isdir(self.model_path):
            model_kwargs["use_safetensors"] = False

        try:
            self.model = ParlerTTSForConditionalGeneration.from_pretrained(
                self.model_path,
                **model_kwargs,
            )
        except Exception:
            model_kwargs.pop("use_safetensors", None)
            self.model = ParlerTTSForConditionalGeneration.from_pretrained(
                self.model_path,
                **model_kwargs,
            )
        self.model.to(self.device)
        self.model.eval()

        self.sampling_rate = getattr(self.model.config, "sampling_rate", 44100)

        # Apply in-place INT8 dynamic quantization on CPU to compress decoder weights and accelerate GEMM
        if quantize and self.device == torch.device("cpu"):
            print("[TTSEngine] Applying in-place INT8 dynamic quantization to decoder linear layers...")
            torch.ao.quantization.quantize_dynamic(
                self.model.decoder,
                {torch.nn.Linear},
                dtype=torch.qint8,
                inplace=True,
            )
            self.is_quantized = True
            gc.collect()
            print("[TTSEngine] Decoder dynamic INT8 quantization completed successfully!")

        # Load tokenizers from local verified copies or Hugging Face Hub
        if os.path.isdir(self.model_path):
            desc_tok_path = (
                os.path.join(self.model_path, "desc_tokenizer")
                if os.path.isdir(os.path.join(self.model_path, "desc_tokenizer"))
                else ("outputs/desc_tokenizer" if os.path.isdir("outputs/desc_tokenizer") else "google/flan-t5-large")
            )
            indic_tok_path = (
                self.model_path
                if os.path.exists(os.path.join(self.model_path, "tokenizer.json")) or os.path.exists(os.path.join(self.model_path, "tokenizer.model"))
                else ("outputs/indic_tokenizer" if os.path.isdir("outputs/indic_tokenizer") else self.model_path)
            )
        else:
            desc_tok_path = "outputs/desc_tokenizer" if os.path.isdir("outputs/desc_tokenizer") else "google/flan-t5-large"
            indic_tok_path = "outputs/indic_tokenizer" if os.path.isdir("outputs/indic_tokenizer") else self.model_path

        tok_kwargs = {"token": hf_token} if hf_token else {}
        try:
            self.desc_tokenizer = AutoTokenizer.from_pretrained(desc_tok_path, use_fast=False, **tok_kwargs)
        except Exception:
            self.desc_tokenizer = AutoTokenizer.from_pretrained(desc_tok_path, **tok_kwargs)

        try:
            self.prompt_tokenizer = AutoTokenizer.from_pretrained(indic_tok_path, use_fast=False, legacy=True, **tok_kwargs)
        except Exception:
            self.prompt_tokenizer = AutoTokenizer.from_pretrained(indic_tok_path, legacy=True, **tok_kwargs)

        # Zero <unk> validation assertion for Tamil script
        test_ta = "வாங்க ஆரம்பிக்கலாம்"
        test_ta_ids = self.prompt_tokenizer.encode(test_ta, add_special_tokens=False)
        unk_id = self.prompt_tokenizer.unk_token_id
        num_unk = sum(1 for tid in test_ta_ids if tid == unk_id)
        assert num_unk == 0, f"FATAL: Tamil text encoded with {num_unk} <unk> tokens in prompt_tokenizer!"
        assert self.prompt_tokenizer.vocab_size > 80000, f"FATAL: prompt_tokenizer vocab size {self.prompt_tokenizer.vocab_size} is too small!"

        self.is_loaded = True
        print(f"[TTSEngine] Model initialization complete! Sampling rate: {self.sampling_rate} Hz")

    def synthesize(
        self,
        text: str,
        voice_id: Optional[str] = None,
        speed: float = 1.0,
        normalize: bool = True,
        max_words_per_chunk: int = 24,
    ) -> Tuple[bytes, float, float, bool]:
        """
        Synthesizes text into 44.1 kHz PCM_16 WAV bytes using persistent quantized model or disk cache.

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

        # 3. Check SHA-256 Disk Cache (check pipe, colon, and 1.00 speed variants)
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
                    print(f"[TTSEngine] Cache read error for {c_key}: {e}. Trying next candidate.")

        cache_key = candidate_keys[0]

        # 4. Synthesize via isolated worker subprocess (keeps Uvicorn memory lean and immune to OOM)
        if not self.is_loaded:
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
            print(f"[TTSEngine] Delegating to synth_worker subprocess for voice {vp.id}...")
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

            # Cache generated WAV
            with open(cache_wav, "wb") as f:
                f.write(wav_bytes)

            import soundfile as sf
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

        # 5. Sentence Chunking
        chunks = chunk_text(clean_text, max_words=max_words_per_chunk)
        if not chunks:
            chunks = [clean_text]

        # 6. Build Description Prompt with Cadence Adjustment
        desc = vp.description
        if speed > 1.15:
            desc = desc + " Delivered at a brisk, energetic pace."
        elif speed < 0.85:
            desc = desc + " Delivered at a slow, deliberate pace."

        d_enc = self.desc_tokenizer(desc, return_tensors="pt").to(self.device)

        # 7. Synthesize Chunks Sequentially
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

            # If a synthesized chunk is suspiciously short (< 0.4s for text > 10 chars), retry with temp=1.0
            seg_duration = len(segment) / float(self.sampling_rate)
            if seg_duration < 0.4 and len(chunk.strip()) > 10:
                print(f"[TTSEngine] Warning: Synthesized chunk suspiciously short ({seg_duration:.2f}s). Retrying with temperature=1.0...")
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
            gc.collect()

        # Append trailing silence pad so the final word is never clipped
        audio_segments.append(trailing_padding)

        # 8. Concatenate & Serialize Audio
        full_audio = np.concatenate(audio_segments) if len(audio_segments) > 1 else audio_segments[0]
        duration_s = float(len(full_audio)) / float(self.sampling_rate)
        latency_s = time.time() - t_start
        rtf = latency_s / duration_s if duration_s > 0 else 0.0

        buffer = io.BytesIO()
        sf.write(buffer, full_audio, self.sampling_rate, format="WAV", subtype="PCM_16")
        wav_bytes = buffer.getvalue()

        # 9. Save to SHA-256 Cache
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
            print(f"[TTSEngine] Failed to write cache for {cache_key}: {e}")

        del d_enc
        gc.collect()

        return wav_bytes, round(duration_s, 2), round(rtf, 2), False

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

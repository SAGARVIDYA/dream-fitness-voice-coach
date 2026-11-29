#!/usr/bin/env python3
"""
app/synth_worker.py - Decoupled TTS Worker Subprocess

Executed as an isolated subprocess by app/engine.py:
1. Loads fine-tuned Indic Parler-TTS into isolated process memory.
2. Applies text normalization and intelligent sentence chunking.
3. Generates high-fidelity 44.1 kHz audio with dynamic token scaling.
4. Serializes output to WAV file on disk.
5. Emits execution metrics as JSON and immediately terminates,
   releasing 100% of memory and commit charge back to Windows OS.
"""

import os
os.environ["USE_TF"] = "0"
os.environ["USE_JAX"] = "0"
os.environ["USE_TORCH"] = "1"
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")
_cpu_threads = str(min(os.cpu_count() or 4, 8))
os.environ["OPENBLAS_NUM_THREADS"] = _cpu_threads
os.environ["MKL_NUM_THREADS"] = _cpu_threads
os.environ["OMP_NUM_THREADS"] = _cpu_threads

import argparse
import gc
import json
import sys
import time
from typing import List, Optional

# Ensure repository root is on sys.path
_repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)

# Force UTF-8 encoding for standard streams on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)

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


def parse_args():
    parser = argparse.ArgumentParser(description="Indic Parler-TTS Worker Subprocess")
    parser.add_argument("--text", type=str, required=True, help="Input text to synthesize")
    parser.add_argument("--voice", type=str, default="mary_en", help="Voice persona ID or alias")
    parser.add_argument("--speed", type=float, default=1.0, help="Speech speed multiplier (0.5 to 2.0)")
    parser.add_argument("--out", type=str, required=True, help="Target output .wav file path")
    parser.add_argument("--model_path", type=str, default=None, help="Path to best_model directory")
    parser.add_argument("--max_words_per_chunk", type=int, default=24, help="Max words per sentence chunk")
    parser.add_argument("--threads", type=int, default=6, help="PyTorch CPU intra-op thread count")
    return parser.parse_args()


def main():
    try:
        _run_worker()
    except Exception as e:
        import traceback
        err_msg = traceback.format_exc()
        print(f"WORKER_ERROR:\n{err_msg}", file=sys.stderr)
        print(f"WORKER_ERROR:\n{err_msg}", file=sys.stdout)
        sys.exit(1)


def _run_worker():
    args = parse_args()
    t_start = time.time()

    # Utilize all available CPU threads for accelerated matrix operations
    torch.set_num_threads(min(args.threads, os.cpu_count() or 4))

    model_path = resolve_model_path(args.model_path)
    hf_token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")

    # 1. Resolve Voice Profile
    print("[Worker] Resolving voice profile...")
    vp: VoiceProfile = voice_manager.resolve_voice(args.voice, text=args.text)

    # 2. Text Normalization
    print("[Worker] Normalizing text...")
    clean_text = normalize_text(args.text, lang=vp.lang)

    # 3. Sentence Chunking
    chunks = chunk_text(clean_text, max_words=args.max_words_per_chunk)
    if not chunks:
        chunks = [clean_text]
    print(f"[Worker] Chunks to process: {len(chunks)}")

    # 4. Load Tokenizers FIRST (before model allocations to prevent SentencePiece OOM)
    print(f"[Worker] Loading tokenizers (model identifier: {model_path})...")
    from transformers import AutoTokenizer

    tok_kwargs = {"token": hf_token} if hf_token else {}
    if os.path.isdir(model_path):
        desc_tok_path = (
            os.path.join(model_path, "desc_tokenizer")
            if os.path.isdir(os.path.join(model_path, "desc_tokenizer"))
            else ("outputs/desc_tokenizer" if os.path.isdir("outputs/desc_tokenizer") else "google/flan-t5-large")
        )
        indic_tok_path = (
            model_path
            if os.path.exists(os.path.join(model_path, "tokenizer.json")) or os.path.exists(os.path.join(model_path, "tokenizer.model"))
            else ("outputs/indic_tokenizer" if os.path.isdir("outputs/indic_tokenizer") else model_path)
        )
    else:
        desc_tok_path = "outputs/desc_tokenizer" if os.path.isdir("outputs/desc_tokenizer") else "google/flan-t5-large"
        indic_tok_path = "outputs/indic_tokenizer" if os.path.isdir("outputs/indic_tokenizer") else model_path

    try:
        desc_tokenizer = AutoTokenizer.from_pretrained(desc_tok_path, use_fast=False, **tok_kwargs)
    except Exception:
        desc_tokenizer = AutoTokenizer.from_pretrained(desc_tok_path, **tok_kwargs)

    try:
        prompt_tokenizer = AutoTokenizer.from_pretrained(indic_tok_path, use_fast=False, legacy=True, **tok_kwargs)
    except Exception:
        prompt_tokenizer = AutoTokenizer.from_pretrained(indic_tok_path, legacy=True, **tok_kwargs)
    print(f"[Worker] Tokenizers loaded from {indic_tok_path} (Prompt vocab: {prompt_tokenizer.vocab_size:,}).")

    # 5. Load Model with Safe Memory Configuration
    print(f"[Worker] Loading model from '{model_path}'...")
    from parler_tts import ParlerTTSForConditionalGeneration

    model_kwargs = {
        "torch_dtype": torch.bfloat16,
        "low_cpu_mem_usage": True,
    }
    if hf_token:
        model_kwargs["token"] = hf_token
    if os.path.isdir(model_path):
        model_kwargs["use_safetensors"] = False

    try:
        model = ParlerTTSForConditionalGeneration.from_pretrained(
            model_path,
            **model_kwargs,
        )
    except Exception:
        model_kwargs.pop("use_safetensors", None)
        model = ParlerTTSForConditionalGeneration.from_pretrained(
            model_path,
            **model_kwargs,
        )
    model.to(device)
    model.eval()
    print("[Worker] Model loaded successfully.")

    sampling_rate = getattr(model.config, "sampling_rate", 44100)

    # 6. Build Description Prompt with Cadence Adjustment
    desc = vp.description
    if args.speed > 1.15:
        desc = desc + " Delivered at a brisk, energetic pace."
    elif args.speed < 0.85:
        desc = desc + " Delivered at a slow, deliberate pace."

    d_enc = desc_tokenizer(desc, return_tensors="pt").to(device)
    print("[Worker] Description prompt encoded.")

    # 7. Synthesize Chunks Sequentially
    audio_segments = []
    silence_padding = np.zeros(int(0.18 * sampling_rate), dtype=np.float32)
    trailing_padding = np.zeros(int(0.25 * sampling_rate), dtype=np.float32)

    for chunk_idx, chunk in enumerate(chunks):
        print(f"[Worker] Processing chunk {chunk_idx + 1}/{len(chunks)}: '{chunk}'")
        p_enc = prompt_tokenizer(chunk, return_tensors="pt").to(device)

        if vp.seed:
            torch.manual_seed(vp.seed + chunk_idx)

        print("[Worker] Starting model.generate (max_new_tokens=2048, min_new_tokens=32)...")
        with torch.no_grad():
            gen = model.generate(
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
        print("[Worker] Generation complete.")

        segment = gen.to(torch.float32).cpu().numpy().squeeze().astype(np.float32)
        if segment.ndim > 1:
            segment = segment.flatten()

        # If a synthesized chunk is suspiciously short (< 0.4s for text > 10 chars), retry with temp=1.0
        seg_duration = len(segment) / float(sampling_rate)
        if seg_duration < 0.4 and len(chunk.strip()) > 10:
            print(f"[Worker] Warning: Synthesized chunk suspiciously short ({seg_duration:.2f}s). Retrying with temperature=1.0...")
            with torch.no_grad():
                gen_retry = model.generate(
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

    # Free model from memory before final processing
    del model, desc_tokenizer, prompt_tokenizer, d_enc
    gc.collect()

    # Append trailing silence pad so the final word is never clipped
    audio_segments.append(trailing_padding)

    # 8. Concatenate & Save WAV
    full_audio = np.concatenate(audio_segments) if len(audio_segments) > 1 else audio_segments[0]
    
    # Peak normalize to -0.5 dB (0.95 peak) for clear, loud acoustics
    max_amp = float(np.max(np.abs(full_audio))) if len(full_audio) > 0 else 0.0
    if max_amp > 1e-5:
        full_audio = (full_audio / max_amp) * 0.95
        
    duration_s = float(len(full_audio)) / float(sampling_rate)
    latency_s = time.time() - t_start
    rtf = latency_s / duration_s if duration_s > 0 else 0.0

    out_dir = os.path.dirname(os.path.abspath(args.out))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    sf.write(args.out, full_audio, sampling_rate, format="WAV", subtype="PCM_16")

    # 8. Clean up and emit JSON metrics
    metrics = {
        "status": "ok",
        "duration_s": round(duration_s, 2),
        "latency_s": round(latency_s, 2),
        "rtf": round(rtf, 2),
        "sampling_rate": sampling_rate,
        "voice_id": vp.id,
        "voice_name": vp.name,
        "lang": vp.lang,
        "chunks_count": len(chunks),
    }

    # Print designated marker line for parent process parsing
    print(f"METRICS_JSON:{json.dumps(metrics)}")


if __name__ == "__main__":
    main()

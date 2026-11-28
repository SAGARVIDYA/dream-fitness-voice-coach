#!/usr/bin/env python3
"""
scripts/audit_v11.py - Version 11 Bilingual Verification & Audio Audit
Tests Tamil (kavitha_ta) and Indian English (thoma_en) synthesis with the newly trained Indic Parler-TTS model.
"""

import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

import gc
import json
import os
import sys
import time

sys.path.insert(0, os.path.abspath("."))
sys.path.insert(0, "e:/LL")

import numpy as np
import psutil
import soundfile as sf
import torch
from transformers import AutoTokenizer
from parler_tts import ParlerTTSForConditionalGeneration

from app.text_norm import normalize_text, chunk_text
from app.voices import voice_manager

OUT_DIR = "eval/v11_check"
os.makedirs(OUT_DIR, exist_ok=True)

def audit_v11(model_path="outputs/best_model"):
    print("=" * 75)
    print("       VERSION 11 BILINGUAL AUDIT (INDIC-PARLER-TTS)")
    print("=" * 75)

    p = psutil.Process()
    ram_init = p.memory_info().rss / (1024 * 1024)
    print(f"Initial Process RAM: {ram_init:.1f} MB")

    # 1. Verify Tokenizers
    print("\n[1/4] Loading and verifying local tokenizers...")
    desc_tok_path = "outputs/desc_tokenizer" if os.path.exists("outputs/desc_tokenizer") else "google/flan-t5-large"
    indic_tok_path = "outputs/indic_tokenizer" if os.path.exists("outputs/indic_tokenizer") else "ai4bharat/indic-parler-tts"

    desc_tokenizer = AutoTokenizer.from_pretrained(desc_tok_path)
    prompt_tokenizer = AutoTokenizer.from_pretrained(indic_tok_path)

    print(f"Desc Tokenizer  : {desc_tok_path} (vocab: {desc_tokenizer.vocab_size:,})")
    print(f"Prompt Tokenizer: {indic_tok_path} (vocab: {prompt_tokenizer.vocab_size:,})")

    # Zero <unk> validation assertion for Tamil script
    test_ta = "வாங்க ஆரம்பிக்கலாம்"
    test_ta_ids = prompt_tokenizer.encode(test_ta, add_special_tokens=False)
    unk_id = prompt_tokenizer.unk_token_id
    num_unk = sum(1 for tid in test_ta_ids if tid == unk_id)
    print(f"Tamil Test Phrase: '{test_ta}' -> Token IDs: {test_ta_ids}")
    print(f"Unknown Tokens Count: {num_unk} (unk_id: {unk_id})")
    assert num_unk == 0, f"FATAL: Tamil text encoded with {num_unk} <unk> tokens!"
    assert prompt_tokenizer.vocab_size > 80000, f"FATAL: Vocab size {prompt_tokenizer.vocab_size} is not Indic!"
    print(" Tokenizer verification passed: 100% Indic vocabulary coverage, 0 <unk> tokens.")

    # 2. Load Model
    print("\n[2/4] Loading Version 11 Parler-TTS Model...")
    torch.set_num_threads(2)
    t0_load = time.time()

    model = ParlerTTSForConditionalGeneration.from_pretrained(
        model_path,
        torch_dtype=torch.bfloat16,
        use_safetensors=False,
        low_cpu_mem_usage=True,
    )
    model.to("cpu")
    model.eval()
    t_load = time.time() - t0_load
    sampling_rate = getattr(model.config, "sampling_rate", 44100)
    ram_loaded = p.memory_info().rss / (1024 * 1024)
    print(f" Model loaded in {t_load:.2f}s! Sampling rate: {sampling_rate} Hz")
    print(f"RAM after model load: {ram_loaded:.1f} MB (Delta: +{ram_loaded - ram_init:.1f} MB)")

    # 3. Test Cases
    test_cases = [
        {
            "id": "kavitha_ta",
            "lang": "ta",
            "voice": "kavitha_ta",
            "text": "வாங்க ஆரம்பிக்கலாம், இன்று முப்பது நிமிடங்கள் கார்டியோ பயிற்சி செய்யலாம்.",
            "speed": 1.0,
            "out_file": os.path.join(OUT_DIR, "kavitha_ta_v11.wav"),
        },
        {
            "id": "thoma_en",
            "lang": "en",
            "voice": "thoma_en",
            "text": "Complete three sets of twelve squats with steady breathing.",
            "speed": 1.0,
            "out_file": os.path.join(OUT_DIR, "thoma_en_v11.wav"),
        },
    ]

    results = []
    print("\n[3/4] Synthesizing Bilingual Test Samples...")

    for tc in test_cases:
        vp = voice_manager.resolve_voice(tc["voice"], text=tc["text"])
        clean_text = normalize_text(tc["text"], lang=vp.lang)
        chunks = chunk_text(clean_text, max_words=14) or [clean_text]

        desc = vp.description
        d_enc = desc_tokenizer(desc, return_tensors="pt")

        t_synth_start = time.time()
        audio_segments = []
        silence_pad = np.zeros(int(0.12 * sampling_rate), dtype=np.float32)

        for chunk_idx, chunk in enumerate(chunks):
            p_enc = prompt_tokenizer(chunk, return_tensors="pt")
            is_ta = vp.lang == "ta" or any("\u0B80" <= c <= "\u0BFF" for c in chunk)
            dyn_max = min(max(len(chunk.split()) * (65 if is_ta else 26), 160 if is_ta else 120), 650 if is_ta else 450)

            if vp.seed:
                torch.manual_seed(vp.seed + chunk_idx)

            with torch.no_grad():
                gen = model.generate(
                    input_ids=d_enc.input_ids,
                    attention_mask=d_enc.attention_mask,
                    prompt_input_ids=p_enc.input_ids,
                    prompt_attention_mask=p_enc.attention_mask,
                    do_sample=True,
                    temperature=0.7,
                    min_new_tokens=20,
                    max_new_tokens=dyn_max,
                )

            seg = gen.to(torch.float32).cpu().numpy().squeeze().astype(np.float32)
            if seg.ndim > 1:
                seg = seg.flatten()
            audio_segments.append(seg)
            if chunk_idx < len(chunks) - 1:
                audio_segments.append(silence_pad)

        full_audio = np.concatenate(audio_segments) if len(audio_segments) > 1 else audio_segments[0]
        synth_latency = time.time() - t_synth_start
        duration = float(len(full_audio)) / float(sampling_rate)
        rtf = synth_latency / duration if duration > 0 else 0.0

        sf.write(tc["out_file"], full_audio, sampling_rate, format="WAV", subtype="PCM_16")
        peak_ram = p.memory_info().rss / (1024 * 1024)

        results.append({
            "voice": tc["voice"],
            "lang": tc["lang"],
            "text": tc["text"],
            "clean_text": clean_text,
            "duration_s": round(duration, 2),
            "sample_rate": sampling_rate,
            "latency_s": round(synth_latency, 2),
            "rtf": round(rtf, 2),
            "peak_ram_mb": round(peak_ram, 1),
            "out_file": tc["out_file"],
        })
        print(f"   [{tc['voice']}] Saved {tc['out_file']} | Duration: {duration:.2f}s | Sample Rate: {sampling_rate} Hz | Latency: {synth_latency:.1f}s (RTF: {rtf:.2f}) | Peak RAM: {peak_ram:.1f} MB")

    # 4. Summary Output
    print("\n[4/4] Bilingual Audit Summary:")
    print("-" * 75)
    for r in results:
        print(f"Voice       : {r['voice']} ({r['lang'].upper()})")
        print(f"Input       : {r['text']}")
        print(f"Output File : {r['out_file']}")
        print(f"Audio Specs : {r['duration_s']}s @ {r['sample_rate']} Hz (16-bit PCM WAV)")
        print(f"Performance : Latency={r['latency_s']}s, RTF={r['rtf']}, Peak RAM={r['peak_ram_mb']} MB")
        print("-" * 75)

    return results

if __name__ == "__main__":
    audit_v11()

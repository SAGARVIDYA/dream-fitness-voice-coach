#!/usr/bin/env python3
"""
scripts/generate_pretrained_samples.py

Generates speech samples using the pre-trained ai4bharat/indic-parler-tts model:
  - Re-test Mary with phonetic normalization (english_female_mary_fixed.wav)
  - 6 additional built-in speakers:
      * tamil_female_kavitha.wav (Kavitha, Tamil)
      * english_female_priya.wav (Priya, English)
      * english_female_meera.wav (Meera, English)
      * english_male_ravi.wav (Ravi, English)
      * english_male_aakash.wav (Aakash, English)
      * tamil_male_dinesh.wav (Dinesh, Tamil)

Outputs are saved in E:\\LL\\PRETRAINED\\ at 44.1 kHz.
"""

import os
import sys
import time
import numpy as np
import soundfile as sf
import torch
from transformers import AutoTokenizer
from parler_tts import ParlerTTSForConditionalGeneration

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)


def main():
    out_dir = r"E:\LL\PRETRAINED"
    os.makedirs(out_dir, exist_ok=True)

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print("=" * 70)
    print(f"Device: {device}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")
    print("Loading ai4bharat/indic-parler-tts model and tokenizers...")
    print("=" * 70)

    snapshot_path = r"C:\Users\Admin\.cache\huggingface\hub\models--ai4bharat--indic-parler-tts\snapshots\660bc53c64ae83150613264111708a0465211237"

    # Load model in FP32
    model = ParlerTTSForConditionalGeneration.from_pretrained(
        snapshot_path,
        torch_dtype=torch.float32,
        low_cpu_mem_usage=True,
        local_files_only=True,
    ).to(device)
    model.eval()

    # Load prompt tokenizer
    prompt_tokenizer = AutoTokenizer.from_pretrained(snapshot_path, local_files_only=True)

    # Load description tokenizer (google/flan-t5-large)
    description_tokenizer = AutoTokenizer.from_pretrained("google/flan-t5-large", local_files_only=True)

    sampling_rate = model.config.sampling_rate
    print(f"Model sampling rate: {sampling_rate} Hz\n")

    # Target batch of new / fixed samples to generate
    samples_to_generate = [
        {
            "filename": "english_female_mary_fixed.wav",
            "lang": "en",
            "speaker": "Mary",
            "text": "Hello! Your training slot at the Velacheri branch is confirmed for tomorrow at six A M.",
            "description": "Mary speaks with a clear, warm Indian English voice in a close-sounding studio environment. Very clear audio.",
        },
        {
            "filename": "tamil_female_kavitha.wav",
            "lang": "ta",
            "speaker": "Kavitha",
            "text": "வணக்கம்! உங்கள் தனிப்பட்ட பயிற்சி வகுப்பு நாளை தொடங்குகிறது, வாழ்த்துகள்.",
            "description": "Kavitha speaks with a clear, warm tone in a close-sounding studio environment. Very clear audio.",
        },
        {
            "filename": "english_female_priya.wav",
            "lang": "en",
            "speaker": "Priya",
            "text": "Welcome to the wellness center. Please ensure you drink enough water before starting your workout.",
            "description": "Priya speaks with a clear, warm Indian English voice in a close-sounding studio environment. Very clear audio.",
        },
        {
            "filename": "english_female_meera.wav",
            "lang": "en",
            "speaker": "Meera",
            "text": "Your personal fitness evaluation has been scheduled. Our certified trainers are ready to guide you.",
            "description": "Meera speaks with a clear, warm Indian English voice in a close-sounding studio environment. Very clear audio.",
        },
        {
            "filename": "english_male_ravi.wav",
            "lang": "en",
            "speaker": "Ravi",
            "text": "Good morning! Consistency in your training routine is the fastest way to achieve your fitness goals.",
            "description": "Ravi speaks with a clear, friendly Indian English male voice in a close-sounding studio environment. Very clear audio.",
        },
        {
            "filename": "english_male_aakash.wav",
            "lang": "en",
            "speaker": "Aakash",
            "text": "Please remember to complete your five-minute warm-up before entering the weight training area.",
            "description": "Aakash speaks with a clear, friendly Indian English male voice in a close-sounding studio environment. Very clear audio.",
        },
        {
            "filename": "tamil_male_dinesh.wav",
            "lang": "ta",
            "speaker": "Dinesh",
            "text": "நண்பர்களே, இன்றைய உடற்பயிற்சியை சரியான முறையில் செய்து உங்கள் ஆரோக்கியத்தை பாதுகாத்துக் கொள்ளுங்கள்.",
            "description": "Dinesh speaks with a clear, friendly male voice in a close-sounding studio environment. Very clear audio.",
        },
    ]

    print(f"Generating {len(samples_to_generate)} speech samples...")
    for idx, s in enumerate(samples_to_generate, 1):
        print(f"\n[{idx}/{len(samples_to_generate)}] Generating {s['filename']} ({s['lang']} - {s['speaker']})...")
        print(f"     Prompt: {s['text']}")
        print(f"     Description: {s['description']}")

        t0 = time.time()
        desc_inputs = description_tokenizer(s["description"], return_tensors="pt").to(device)
        prompt_inputs = prompt_tokenizer(s["text"], return_tensors="pt").to(device)

        with torch.no_grad():
            generation = model.generate(
                input_ids=desc_inputs.input_ids,
                attention_mask=desc_inputs.attention_mask,
                prompt_input_ids=prompt_inputs.input_ids,
                prompt_attention_mask=prompt_inputs.attention_mask,
                do_sample=True,
                temperature=1.0,
                min_new_tokens=10,
            )

        audio_arr = generation.cpu().numpy().squeeze()
        elapsed = time.time() - t0

        out_path = os.path.join(out_dir, s["filename"])
        sf.write(out_path, audio_arr, sampling_rate)

        info = sf.info(out_path)
        print(f"     -> Saved: {out_path} ({info.duration:.2f}s, {info.samplerate} Hz, took {elapsed:.2f}s)")

    # Complete audit of all WAV files in E:\LL\PRETRAINED\
    all_files = sorted([f for f in os.listdir(out_dir) if f.endswith(".wav")])
    full_report = []
    for f in all_files:
        f_path = os.path.join(out_dir, f)
        info = sf.info(f_path)
        full_report.append({
            "filename": f,
            "duration": info.duration,
            "samplerate": info.samplerate,
            "channels": info.channels,
            "size_kb": os.path.getsize(f_path) / 1024.0,
            "path": f_path,
        })

    print("\n" + "=" * 90)
    print("               COMPLETE PRETRAINED SAMPLES AUDIT REPORT")
    print("=" * 90)
    print(f"{'Filename':<32} | {'Duration (s)':<12} | {'Sample Rate':<12} | {'Size (KB)':<10} | {'Path'}")
    print("-" * 90)
    for r in full_report:
        print(f"{r['filename']:<32} | {r['duration']:<12.2f} | {r['samplerate']:<12} | {r['size_kb']:<10.1f} | {r['path']}")
    print("=" * 90)


if __name__ == "__main__":
    main()

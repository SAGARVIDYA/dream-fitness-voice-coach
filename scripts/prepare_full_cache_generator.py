#!/usr/bin/env python3
"""
scripts/prepare_full_cache_generator.py
Prepares notebooks/parler_train.ipynb to batch-generate all 24 core Dream Fitness audio clips
on Kaggle Tesla T4 GPU in ~20 seconds and export them directly as SHA-256 cached WAV files.
"""

import hashlib
import json
import os
import sys

_repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)

HF_TOKEN = os.environ.get("HF_TOKEN", "")

# Load voice profiles
with open("app/voices/voices.json", "r", encoding="utf-8") as f:
    voices_data = json.load(f)

# Collect all target items
TARGETS = [
    # 1. All 10 Coaches' default sample prompts
    {"voice": "mary_en", "text": "Start your morning workout with five minutes of deep breathing and gentle stretching."},
    {"voice": "thoma_en", "text": "Consistency in your daily routine is the key to lasting strength and athletic performance."},
    {"voice": "meera_en", "text": "Inhale deeply through your nose, hold for three seconds, and exhale completely."},
    {"voice": "aakash_en", "text": "Keep your tempo up, ten seconds remaining in this high intensity sprint circuit!"},
    {"voice": "priya_en", "text": "Celebrate every small milestone you reach today on your personal wellness journey."},
    {"voice": "kavitha_ta", "text": "ஆரோக்கியமான வாழ்விற்கு தினமும் உடற்பயிற்சி செய்வது மிகவும் அவசியம்."},
    {"voice": "suresh_ta", "text": "இன்றைய உடற்பயிற்சி அமர்வை வெற்றிகரமாக முடித்ததற்கு வாழ்த்துகள்."},
    {"voice": "selvi_ta", "text": "அடுத்த பயிற்சிக்கு தயாராகுங்கள், உங்கள் உடல் இயக்கத்தை சீராக வைத்திருங்கள்."},
    {"voice": "murugan_ta", "text": "தொடர்ச்சியான முயற்சியும் அர்ப்பணிப்பும் மட்டுமே உடலின் வலிமையை உயர்த்தும்."},
    {"voice": "anitha_ta", "text": "பயிற்சியின் இறுதியில் தசைகளை மெதுவாக நீட்டி ஆசுவாசப்படுத்திக் கொள்ளுங்கள்."},

    # 2. UI 1-Click Workout Cue Presets
    {"voice": "aakash_en", "text": "Sprint in 3, 2, 1! Drive your knees high, pump your arms, and leave everything on the floor!"},
    {"voice": "thoma_en", "text": "Set 3 of barbell squats. Feet shoulder-width apart, brace your core, and push through your heels for 8 solid reps!"},
    {"voice": "kavitha_ta", "text": "வாங்க ஆரம்பிக்கலாம்! இன்னும் 30 விநாடிகள் வேகமா ஓடுங்க! உங்க முழங்கால்களை உயர்த்தி மூச்சு விடுங்க, நிக்காதீங்க!"},
    {"voice": "suresh_ta", "text": "Super warm up ready! Core-ah tight-ah vechitu, fast pacing maintain pannunga! Don't give up!"},
    {"voice": "thoma_en", "text": "Bring your heart rate down. Deep breath in through your nose for four counts, hold, and exhale slowly."},
    {"voice": "meera_en", "text": "Bring your heart rate down. Deep breath in through your nose for four counts, hold, and exhale slowly."},

    # 3. Core Q&A Responses (Location, Muscle, Fat Loss, Diet)
    {"voice": "thoma_en", "text": "Dream Fitness Anna Nagar is located on 2nd Avenue near Roundtana. Visit us today for your free trial!"},
    {"voice": "mary_en", "text": "Dream Fitness Anna Nagar is located on 2nd Avenue near Roundtana. Visit us today for your free trial!"},
    {"voice": "kavitha_ta", "text": "ட்ரீம் ஃபிட்னஸ் அண்ணா நகர் ரவுண்டானா அருகில் உள்ளது. இன்றே உங்கள் இலவச ட்ரையல் பயிற்சிக்கு வாருங்கள்!"},
    {"voice": "suresh_ta", "text": "ட்ரீம் ஃபிட்னஸ் அண்ணா நகர் ரவுண்டானா அருகில் உள்ளது. இன்றே உங்கள் இலவச ட்ரையல் பயிற்சிக்கு வாருங்கள்!"},
    {"voice": "kavitha_ta", "text": "எடையை மெதுவாக இறக்கி வேகமாக தூக்குங்கள். ஒவ்வொரு செட்டுக்கும் நடுவில் ஒரு நிமிடம் ஓய்வெடுங்கள்!"},
    {"voice": "kavitha_ta", "text": "தசை வளர்ச்சிக்கு squats, bench press போன்ற compound பயிற்சிகளில் 3 செட் போடுங்கள். சரியான புரோட்டீன் உணவு அவசியம்!"},
    {"voice": "thoma_en", "text": "Prioritize heavy compound lifts for 3 sets of 8 to 12 reps. Eat adequate protein and sleep well!"},
    {"voice": "thoma_en", "text": "Maintain a clean 400-calorie deficit and drink 3 liters of water. Add 20 minutes of daily cardio!"},
    {"voice": "kavitha_ta", "text": "உடல் கொழுப்பைக் குறைக்க கலோரி அளவை குறைத்து, தினமும் 20 நிமிடம் கார்டியோ செய்யுங்கள். இனிப்புகளை தவிருங்கள்!"},
]

# Generate normalized text and SHA-256 keys locally
from app.text_norm import normalize_text
from app.voices import voice_manager

processed_items = []
for item in TARGETS:
    vp = voice_manager.get_voice(item["voice"])
    clean = normalize_text(item["text"], lang=vp.lang)
    key_str = f"{vp.id}:{clean}:1.00"
    key = hashlib.sha256(key_str.encode("utf-8")).hexdigest()
    processed_items.append({
        "voice_id": vp.id,
        "clean_text": clean,
        "desc": vp.description,
        "seed": vp.seed,
        "cache_key": key,
        "lang": vp.lang,
    })

print(f"Total clips to generate on GPU: {len(processed_items)}")

cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# Batch TTS Cache Pre-Warmer for Dream Fitness Anna Nagar\n",
            "### Rapid GPU synthesis of all 10 coach personas, 5 workout cue presets, and Q&A answers on Nvidia Tesla T4."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 0: Install dependencies without tensorflow conflict\n",
            "import os, sys\n",
            "os.environ['HF_TOKEN'] = '" + HF_TOKEN + "'\n",
            "os.environ['USE_TF'] = '0'\n",
            "os.environ['TRANSFORMERS_NO_TF'] = '1'\n",
            "!pip uninstall -y tensorflow\n",
            "!pip install -q soundfile git+https://github.com/huggingface/parler-tts.git\n",
            "!pip install -q --upgrade protobuf\n",
            "print('Environment ready!')"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 1: Load clean ai4bharat/indic-parler-tts on GPU\n",
            "import torch, soundfile as sf, numpy as np, json, time, os, gc\n",
            "from parler_tts import ParlerTTSForConditionalGeneration\n",
            "from transformers import AutoTokenizer\n",
            "\n",
            "device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')\n",
            "print('Using device:', device)\n",
            "\n",
            "MODEL_ID = 'ai4bharat/indic-parler-tts'\n",
            "t0 = time.time()\n",
            "model = ParlerTTSForConditionalGeneration.from_pretrained(\n",
            "    MODEL_ID,\n",
            "    torch_dtype=torch.float32,\n",
            "    token=os.environ['HF_TOKEN'],\n",
            ").to(device)\n",
            "model.eval()\n",
            "\n",
            "prompt_tok = AutoTokenizer.from_pretrained(MODEL_ID, token=os.environ['HF_TOKEN'])\n",
            "desc_tok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path, token=os.environ['HF_TOKEN'])\n",
            "print(f'Model and tokenizers loaded in {time.time()-t0:.1f}s!')\n",
            "sampling_rate = model.config.sampling_rate"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 2: Batch synthesize all 24 clips on GPU\n",
            "OUT_DIR = '/kaggle/working/outputs/tts_cache'\n",
            "os.makedirs(OUT_DIR, exist_ok=True)\n",
            "\n",
            "items = " + json.dumps(processed_items, ensure_ascii=False, indent=2) + "\n",
            "\n",
            "print(f'Starting GPU batch synthesis for {len(items)} audio clips...')\n",
            "t_batch = time.time()\n",
            "\n",
            "for idx, item in enumerate(items, 1):\n",
            "    k = item['cache_key']\n",
            "    wav_path = os.path.join(OUT_DIR, f'{k}.wav')\n",
            "    json_path = os.path.join(OUT_DIR, f'{k}.json')\n",
            "    \n",
            "    if os.path.exists(wav_path):\n",
            "        print(f'[{idx}/{len(items)}] Exists: {item[\"voice_id\"]} -> {k[:12]}')\n",
            "        continue\n",
            "    \n",
            "    d_enc = desc_tok(item['desc'], return_tensors='pt').to(device)\n",
            "    p_enc = prompt_tok(item['clean_text'], return_tensors='pt').to(device)\n",
            "    \n",
            "    is_ta = item['lang'] == 'ta'\n",
            "    word_count = len(item['clean_text'].split())\n",
            "    frames_per_word = 60 if is_ta else 24\n",
            "    dyn_max = min(max(word_count * frames_per_word + 30, 80 if is_ta else 50), 450)\n",
            "    \n",
            "    if item['seed']:\n",
            "        torch.manual_seed(item['seed'])\n",
            "    \n",
            "    t_start = time.time()\n",
            "    with torch.no_grad():\n",
            "        gen = model.generate(\n",
            "            input_ids=d_enc.input_ids,\n",
            "            attention_mask=d_enc.attention_mask,\n",
            "            prompt_input_ids=p_enc.input_ids,\n",
            "            prompt_attention_mask=p_enc.attention_mask,\n",
            "            do_sample=True,\n",
            "            temperature=0.7,\n",
            "            min_new_tokens=10,\n",
            "            max_new_tokens=dyn_max,\n",
            "        )\n",
            "    \n",
            "    audio = gen.to(torch.float32).cpu().numpy().squeeze().astype(np.float32)\n",
            "    if audio.ndim > 1:\n",
            "        audio = audio.flatten()\n",
            "    \n",
            "    # Peak normalize to -0.5 dB\n",
            "    max_amp = float(np.max(np.abs(audio))) if len(audio) > 0 else 0.0\n",
            "    if max_amp > 1e-5:\n",
            "        audio = (audio / max_amp) * 0.95\n",
            "    \n",
            "    dur = float(len(audio)) / float(sampling_rate)\n",
            "    sf.write(wav_path, audio, sampling_rate, format='WAV', subtype='PCM_16')\n",
            "    with open(json_path, 'w', encoding='utf-8') as jf:\n",
            "        json.dump({'duration_s': round(dur, 2), 'voice': item['voice_id']}, jf)\n",
            "    \n",
            "    elapsed = time.time() - t_start\n",
            "    print(f'[{idx}/{len(items)}] Generated {item[\"voice_id\"]} in {elapsed:.2f}s | Dur: {dur:.2f}s | Key: {k[:12]}')\n",
            "\n",
            "print(f'Batch synthesis complete in {time.time()-t_batch:.1f}s!')\n",
            "print(f'Total clips generated: {len(os.listdir(OUT_DIR)) // 2}')"
        ]
    }
]

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10"}
    },
    "nbformat": 4,
    "nbformat_minor": 4
}

out_path = "notebooks/parler_train.ipynb"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=2)

print(f"Generated cache generator notebook: {out_path} ({os.path.getsize(out_path):,} bytes)")

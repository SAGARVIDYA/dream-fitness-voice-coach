#!/usr/bin/env python3
"""
scripts/prepare_dac_encode_notebook.py
Builds notebooks/encode_tokens.ipynb to encode all 5,562 audio files
into (seq_len, 9) DAC tokens on Kaggle Tesla T4 GPU.
"""

import json
import os

HF_TOKEN = os.environ.get("HF_TOKEN", "")

cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# Indic Parler-TTS Phase 4: 44.1 kHz DAC Audio Token Extraction\n",
            "### Pre-encodes 5,562 clean WAV files into compact `(seq_len, 9)` Descript Audio Codec tokens\n",
            "\n",
            "This notebook executes **Phase 4 Audio Tokenization** on Kaggle GPU (Tesla T4):\n",
            "- Model: `ylacombe/dac_44khz` (9 codebooks at 44,100 Hz)\n",
            "- Input: 5,562 clean 44.1 kHz mono WAV files from `/kaggle/input/indic-parler-tts-clean-subset`\n",
            "- Output: `/kaggle/working/dac_tokens/*.pt` (each of shape `(seq_len, 9)` in `torch.int16`)\n",
            "- Archive: `/kaggle/working/dac_tokens.zip` for instant download and Kaggle dataset sync\n",
            "- Manifest: `/kaggle/working/token_manifest.csv` verifying 1:1 parity (5,562 / 5,562)"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 0: Environment Setup\n",
            "!pip uninstall -y tensorflow tensorboard\n",
            "!pip install -q \"torch>=2.2.0\" \"transformers>=4.43.0\" \"descript-audio-codec>=1.0.0\" soundfile pandas\n",
            "print(' Environment packages installed successfully!')"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 1: Hardware & Device Verification\n",
            "import os\n",
            "os.environ['USE_TF'] = '0'\n",
            "os.environ['USE_TORCH'] = '1'\n",
            f"os.environ['HF_TOKEN'] = '{HF_TOKEN}'\n",
            "\n",
            "import torch\n",
            "assert torch.cuda.is_available(), 'CRITICAL ERROR: GPU not detected! Enable GPU in Kaggle settings.'\n",
            "device = torch.device('cuda:0')\n",
            "gpu_name = torch.cuda.get_device_name(0)\n",
            "vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)\n",
            "print('=' * 65)\n",
            "print(f'GPU Device Name      : {gpu_name}')\n",
            "print(f'Total Dedicated VRAM : {vram_gb:.2f} GB')\n",
            "print('=' * 65)"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 2: Verify Attached Dataset Mount\n",
            "import os\n",
            "import pandas as pd\n",
            "\n",
            "DATASET_DIR = None\n",
            "candidates = [\n",
            "    '/kaggle/input/indic-parler-tts-clean-subset',\n",
            "    '/kaggle/input/indic-parler-tts-clean-subset/indic-parler-tts-clean-subset',\n",
            "]\n",
            "for c in candidates:\n",
            "    if os.path.exists(c) and os.path.exists(os.path.join(c, 'metadata.csv')):\n",
            "        DATASET_DIR = c\n",
            "        break\n",
            "\n",
            "if DATASET_DIR is None:\n",
            "    print('Scanning /kaggle/input ...')\n",
            "    if os.path.exists('/kaggle/input'):\n",
            "        for root, dirs, files in os.walk('/kaggle/input'):\n",
            "            if 'metadata.csv' in files:\n",
            "                DATASET_DIR = root\n",
            "                print(f'Found metadata.csv in: {DATASET_DIR}')\n",
            "                break\n",
            "\n",
            "assert DATASET_DIR is not None, f'Dataset not found in /kaggle/input! Available: {os.listdir(\"/kaggle/input\") if os.path.exists(\"/kaggle/input\") else \"None\"}'\n",
            "print(f'Using DATASET_DIR: {DATASET_DIR}')\n",
            "\n",
            "meta_path = os.path.join(DATASET_DIR, 'metadata.csv')\n",
            "df_meta = pd.read_csv(meta_path, sep='|')\n",
            "print(f'Loaded metadata.csv: {len(df_meta):,} clips across {df_meta[\"speaker\"].nunique()} speakers.')\n",
            "print(df_meta.groupby(['lang', 'split']).size())\n",
            "\n",
            "audio_dir = os.path.join(DATASET_DIR, 'audio')\n",
            "if not os.path.exists(audio_dir):\n",
            "    for root, dirs, files in os.walk(DATASET_DIR):\n",
            "        wavs = [f for f in files if f.endswith('.wav')]\n",
            "        if len(wavs) > 100:\n",
            "            audio_dir = root\n",
            "            break\n",
            "print(f'Audio directory located at: {audio_dir}')\n",
            "actual_wavs = [f for f in os.listdir(audio_dir) if f.endswith('.wav')]\n",
            "print(f'Audio directory contains: {len(actual_wavs):,} WAV files.')\n",
            "assert len(df_meta) == len(actual_wavs) == 5562, f'Expected 5,562 clips, got {len(actual_wavs)}'"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 3: Load DAC Model (ylacombe/dac_44khz)\n",
            "from transformers import DacModel\n",
            "\n",
            "MODEL_ID = 'ylacombe/dac_44khz'\n",
            "print(f'Loading DAC Model from: {MODEL_ID} ...')\n",
            "model = DacModel.from_pretrained(MODEL_ID, token=os.environ['HF_TOKEN']).to(device)\n",
            "model.eval()\n",
            "\n",
            "print(f' DAC Model Loaded Successfully!')\n",
            "print(f'Sampling Rate: {model.config.sampling_rate} Hz')\n",
            "print(f'Codebooks    : {model.config.n_codebooks}')\n",
            "assert model.config.sampling_rate == 44100, 'Sampling rate mismatch!'\n",
            "assert model.config.n_codebooks == 9, 'Codebooks mismatch!'"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 4: Batch Pre-Encoding Pipeline\n",
            "import time\n",
            "import soundfile as sf\n",
            "import numpy as np\n",
            "\n",
            "out_tokens_dir = '/kaggle/working/dac_tokens'\n",
            "os.makedirs(out_tokens_dir, exist_ok=True)\n",
            "\n",
            "print('=' * 75)\n",
            "print('         STARTING DAC AUDIO PRE-ENCODING (5,562 CLIPS)')\n",
            "print('=' * 75)\n",
            "\n",
            "records = []\n",
            "total_clips = len(df_meta)\n",
            "t_start = time.time()\n",
            "total_audio_sec = 0.0\n",
            "\n",
            "for idx, row in df_meta.iterrows():\n",
            "    audio_rel = row['audio_path']\n",
            "    full_wav_path = os.path.join(DATASET_DIR, audio_rel)\n",
            "    if not os.path.exists(full_wav_path):\n",
            "        full_wav_path = os.path.join(audio_dir, os.path.basename(audio_rel))\n",
            "\n",
            "    # Read 44.1 kHz mono audio\n",
            "    wav, sr = sf.read(full_wav_path)\n",
            "    if len(wav.shape) > 1:\n",
            "        wav = wav.mean(axis=1)\n",
            "    dur = len(wav) / float(sr)\n",
            "    total_audio_sec += dur\n",
            "\n",
            "    # Shape: (1, 1, time_steps)\n",
            "    input_tensor = torch.from_numpy(wav).float().unsqueeze(0).unsqueeze(0).to(device)\n",
            "\n",
            "    with torch.no_grad():\n",
            "        encoded = model.encode(input_tensor)\n",
            "        audio_codes = encoded.audio_codes\n",
            "\n",
            "    # Transpose from (1, 9, seq_len) to (seq_len, 9) in int16\n",
            "    tokens = audio_codes.squeeze(0).transpose(0, 1).cpu().to(torch.int16)\n",
            "    seq_len, num_cb = tokens.shape\n",
            "\n",
            "    # Save compact .pt token file\n",
            "    base_name = os.path.splitext(os.path.basename(audio_rel))[0]\n",
            "    token_filename = f'{base_name}.pt'\n",
            "    token_save_path = os.path.join(out_tokens_dir, token_filename)\n",
            "    torch.save(tokens, token_save_path)\n",
            "\n",
            "    records.append({\n",
            "        'audio_path': audio_rel,\n",
            "        'token_file': token_filename,\n",
            "        'seq_len': seq_len,\n",
            "        'duration': round(dur, 2),\n",
            "        'speaker': row['speaker'],\n",
            "        'lang': row['lang'],\n",
            "        'split': row['split'],\n",
            "    })\n",
            "\n",
            "    if (idx + 1) % 500 == 0 or (idx + 1) == total_clips:\n",
            "        elapsed = time.time() - t_start\n",
            "        rate = (idx + 1) / elapsed\n",
            "        rtf = elapsed / total_audio_sec if total_audio_sec > 0 else 0\n",
            "        print(f'[{idx+1:>5d}/{total_clips}] Rate: {rate:5.1f} clips/s | RTF: {rtf:5.3f}x | Audio: {total_audio_sec/60:.1f}m encoded in {elapsed/60:.1f}m')\n",
            "\n",
            "elapsed_total = time.time() - t_start\n",
            "print('=' * 75)\n",
            "print(f' Pre-encoding Complete! {len(records):,} clips encoded in {elapsed_total/60:.2f} minutes.')\n",
            "print(f'Total Audio Encoded: {total_audio_sec/3600:.2f} hours (Average RTF: {elapsed_total/total_audio_sec:.4f}x)')\n",
            "print('=' * 75)"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 5: Verify 1:1 Parity and Zero Corruption\n",
            "df_tokens = pd.DataFrame(records)\n",
            "print('--- Verifying Token Parity ---')\n",
            "saved_tokens = os.listdir(out_tokens_dir)\n",
            "print(f'Total .pt files in dac_tokens/: {len(saved_tokens):,}')\n",
            "assert len(saved_tokens) == 5562, f'Expected 5,562 files, got {len(saved_tokens)}'\n",
            "assert len(df_tokens) == 5562, 'Manifest row count mismatch!'\n",
            "\n",
            "# Verify a sample of 20 random token files load cleanly\n",
            "import random\n",
            "random.seed(42)\n",
            "sample_files = random.sample(saved_tokens, 20)\n",
            "for f in sample_files:\n",
            "    t_data = torch.load(os.path.join(out_tokens_dir, f), map_location='cpu')\n",
            "    assert t_data.shape[1] == 9, f'Shape mismatch in {f}: {t_data.shape}'\n",
            "    assert t_data.shape[0] > 0, f'Empty tensor in {f}'\n",
            "    assert t_data.dtype == torch.int16, f'Dtype mismatch in {f}: {t_data.dtype}'\n",
            "\n",
            "print(' Zero corruption verified! All 20 sample files verified with exact (seq_len, 9) torch.int16 tensors.')\n",
            "\n",
            "# Save token manifest CSV\n",
            "manifest_csv_path = '/kaggle/working/token_manifest.csv'\n",
            "df_tokens.to_csv(manifest_csv_path, index=False)\n",
            "print(f'Saved token manifest to: {manifest_csv_path}')"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 6: Create Compact Zip Archive for Download & Kaggle Dataset Sync\n",
            "import zipfile\n",
            "print('\\nCreating compressed dac_tokens.zip archive via Python zipfile...')\n",
            "zip_path = '/kaggle/working/dac_tokens.zip'\n",
            "token_files = [f for f in os.listdir(out_tokens_dir) if f.endswith('.pt')]\n",
            "with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:\n",
            "    for i, f in enumerate(token_files):\n",
            "        zf.write(os.path.join(out_tokens_dir, f), arcname=f)\n",
            "        if (i + 1) % 1000 == 0 or (i + 1) == len(token_files):\n",
            "            print(f'Archived [{i+1:>5d}/{len(token_files)}] token files...')\n",
            "\n",
            "zip_size_mb = os.path.getsize(zip_path) / (1024**2)\n",
            "print(f' Created {zip_path}: {zip_size_mb:.2f} MB ({len(token_files)} files archived)')\n",
            "print('Ready for download and integration into training pipeline!')"
        ]
    }
]

nb_dict = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        },
        "language_info": {
            "name": "python",
            "version": "3.10.0"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 5
}

target_path = os.path.abspath("notebooks/encode_tokens.ipynb")
with open(target_path, "w", encoding="utf-8") as f:
    json.dump(nb_dict, f, indent=2, ensure_ascii=False)

print(f"Generated clean DAC encoding notebook at: {target_path} ({len(cells)} cells)")

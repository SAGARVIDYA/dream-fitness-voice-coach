#!/usr/bin/env python3
"""
scripts/prepare_clean_rollback_notebook.py
Prepares notebooks/parler_train.ipynb to download, verify, and shard the clean
ai4bharat/indic-parler-tts base model on Kaggle Tesla T4 GPU in ~2 minutes.
"""

import json
import os

HF_TOKEN = os.environ.get("HF_TOKEN", "")

cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# Clean Indic Parler-TTS Base Model Rollback\n",
            "### Downloads the pristine, unmodified ai4bharat/indic-parler-tts model, verifies speech, and shards to bfloat16 PyTorch bin format for low-memory CPU serving."
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 0: Install dependencies\n",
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
            "# Step 1: Load pristine ai4bharat/indic-parler-tts model & dual tokenizers\n",
            "import torch\n",
            "import soundfile as sf\n",
            "import time, json, gc, os\n",
            "from parler_tts import ParlerTTSForConditionalGeneration\n",
            "from transformers import AutoTokenizer\n",
            "\n",
            "device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')\n",
            "print('Using device:', device)\n",
            "\n",
            "MODEL_ID = 'ai4bharat/indic-parler-tts'\n",
            "print(f'Loading clean base model from {MODEL_ID} ...')\n",
            "t0 = time.time()\n",
            "model = ParlerTTSForConditionalGeneration.from_pretrained(\n",
            "    MODEL_ID,\n",
            "    torch_dtype=torch.float32,\n",
            "    token=os.environ['HF_TOKEN'],\n",
            ").to(device)\n",
            "model.eval()\n",
            "\n",
            "prompt_tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, token=os.environ['HF_TOKEN'])\n",
            "desc_tokenizer = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path, token=os.environ['HF_TOKEN'])\n",
            "print(f'Model and tokenizers loaded in {time.time() - t0:.1f}s!')\n",
            "print(f'Prompt Vocab Size: {prompt_tokenizer.vocab_size:,}')"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 2: Synthesize and Verify Audio for Thoma (EN) and Kavitha (TA)\n",
            "os.makedirs('/kaggle/working/outputs/samples', exist_ok=True)\n",
            "\n",
            "test_cases = [\n",
            "    {\n",
            "        'voice': 'thoma_en',\n",
            "        'desc': 'Thoma speaks in a clear, deep, warm Indian English voice with a moderate pace. Very clear audio.',\n",
            "        'prompt': 'Welcome to Dream Fitness Anna Nagar. Start your workout today with steady breathing.',\n",
            "        'out': '/kaggle/working/outputs/samples/test_thoma_clean.wav',\n",
            "    },\n",
            "    {\n",
            "        'voice': 'kavitha_ta',\n",
            "        'desc': 'Kavitha delivers clear speech with a bright, clear tone at a steady pace in a clean studio room. Very clear audio.',\n",
            "        'prompt': 'ட்ரீம் ஃபிட்னஸ் அண்ணா நகருக்கு உங்களை அன்புடன் வரவேற்கிறோம். இன்றே தொடங்குங்கள்!',\n",
            "        'out': '/kaggle/working/outputs/samples/test_kavitha_clean.wav',\n",
            "    },\n",
            "]\n",
            "\n",
            "for tc in test_cases:\n",
            "    print(f\"Synthesizing {tc['voice']} ...\")\n",
            "    d_enc = desc_tokenizer(tc['desc'], return_tensors='pt').to(device)\n",
            "    p_enc = prompt_tokenizer(tc['prompt'], return_tensors='pt').to(device)\n",
            "    t_start = time.time()\n",
            "    with torch.no_grad():\n",
            "        gen = model.generate(\n",
            "            input_ids=d_enc.input_ids,\n",
            "            attention_mask=d_enc.attention_mask,\n",
            "            prompt_input_ids=p_enc.input_ids,\n",
            "            prompt_attention_mask=p_enc.attention_mask,\n",
            "            do_sample=True,\n",
            "            temperature=0.7,\n",
            "            max_new_tokens=400,\n",
            "        )\n",
            "    audio = gen.to(torch.float32).cpu().numpy().squeeze()\n",
            "    sf.write(tc['out'], audio, model.config.sampling_rate)\n",
            "    print(f\"  -> Done in {time.time() - t_start:.2f}s | Audio duration: {len(audio)/model.config.sampling_rate:.2f}s | Saved: {tc['out']}\")"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 3: Shard weights into 11 bfloat16 PyTorch .bin files for low-memory serving\n",
            "OUT_DIR = '/kaggle/working/outputs/best_model'\n",
            "os.makedirs(OUT_DIR, exist_ok=True)\n",
            "\n",
            "print('Saving tokenizers & config to', OUT_DIR)\n",
            "prompt_tokenizer.save_pretrained(OUT_DIR)\n",
            "desc_tokenizer.save_pretrained(os.path.join(OUT_DIR, 'desc_tokenizer'))\n",
            "\n",
            "cfg = model.config.to_dict()\n",
            "cfg['torch_dtype'] = 'bfloat16'\n",
            "with open(os.path.join(OUT_DIR, 'config.json'), 'w') as f:\n",
            "    json.dump(cfg, f, indent=2)\n",
            "\n",
            "with open(os.path.join(OUT_DIR, 'training_metric.json'), 'w') as f:\n",
            "    json.dump({'status': 'clean_pretrained_base_model', 'source': 'ai4bharat/indic-parler-tts'}, f, indent=2)\n",
            "\n",
            "print('Extracting state dict in bfloat16...')\n",
            "sd = model.state_dict()\n",
            "bf16_sd = {k: v.to(torch.bfloat16) if v.is_floating_point() else v.cpu() for k, v in sd.items()}\n",
            "del model\n",
            "torch.cuda.empty_cache()\n",
            "gc.collect()\n",
            "\n",
            "keys = sorted(list(bf16_sd.keys()))\n",
            "total_keys = len(keys)\n",
            "NUM_SHARDS = 11\n",
            "shard_size = (total_keys + NUM_SHARDS - 1) // NUM_SHARDS\n",
            "\n",
            "weight_map = {}\n",
            "total_bytes = 0\n",
            "\n",
            "for s_idx in range(NUM_SHARDS):\n",
            "    s_keys = keys[s_idx * shard_size : (s_idx + 1) * shard_size]\n",
            "    if not s_keys:\n",
            "        continue\n",
            "    shard_name = f'pytorch_model-{s_idx+1:05d}-of-{NUM_SHARDS:05d}.bin'\n",
            "    shard_path = os.path.join(OUT_DIR, shard_name)\n",
            "    sub_sd = {k: bf16_sd[k] for k in s_keys}\n",
            "    torch.save(sub_sd, shard_path)\n",
            "    sz_mb = os.path.getsize(shard_path) / (1024 * 1024)\n",
            "    total_bytes += os.path.getsize(shard_path)\n",
            "    for k in s_keys:\n",
            "        weight_map[k] = shard_name\n",
            "    print(f'  Saved shard {s_idx+1}/{NUM_SHARDS}: {shard_name} ({sz_mb:.1f} MB, {len(s_keys)} keys)')\n",
            "\n",
            "index_data = {\n",
            "    'metadata': {'total_size': total_bytes},\n",
            "    'weight_map': weight_map\n",
            "}\n",
            "with open(os.path.join(OUT_DIR, 'pytorch_model.bin.index.json'), 'w') as f:\n",
            "    json.dump(index_data, f, indent=2)\n",
            "\n",
            "print(f'Sharding complete! Total model size: {total_bytes / (1024*1024):.1f} MB across {NUM_SHARDS} shards.')\n",
            "print('SUCCESS: Clean base model ready for direct low-memory serving!')"
        ]
    }
]

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        },
        "language_info": {
            "name": "python",
            "version": "3.10"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 4
}

out_path = "notebooks/parler_train.ipynb"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=2)

print(f"Generated clean rollback notebook: {out_path} ({os.path.getsize(out_path):,} bytes)")

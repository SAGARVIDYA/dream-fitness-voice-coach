"""
app/config.py - Core configuration for Dream Fitness Voice Coach

Blocks TensorFlow and JAX auto-imports so Parler-TTS and transformers never
crash on Google Colab or environments with pre-installed TensorFlow/JAX.
"""

import os
import sys

# 1. Block TensorFlow & JAX auto-imports across transformers & accelerate
os.environ["USE_TF"] = "0"
os.environ["USE_JAX"] = "0"
os.environ["USE_TORCH"] = "1"
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")

# 2. Model & Tokenizer Paths
TTS_MODEL_ID = os.environ.get("TTS_MODEL_ID", "ai4bharat/indic-parler-tts")
MODEL_DIR = os.environ.get("MODEL_PATH") or os.environ.get("MODEL_DIR") or "outputs/best_model"
CACHE_DIR = os.environ.get("TTS_CACHE_DIR", "outputs/tts_cache")

# 3. Candidate local directories for fine-tuned best_model weights
LOCAL_MODEL_DIRS = [
    os.environ.get("MODEL_PATH"),
    os.environ.get("MODEL_DIR"),
    "outputs/best_model",
    "best_model",
    "../outputs/best_model",
]
LOCAL_MODEL_DIRS = [d for d in LOCAL_MODEL_DIRS if d]

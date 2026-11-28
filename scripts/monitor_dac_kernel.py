#!/usr/bin/env python3
"""
scripts/monitor_dac_kernel.py
Monitors Kaggle DAC token extraction kernel, downloads dac_tokens.zip,
unpacks it, and verifies 1:1 parity with metadata_descriptions.csv.
"""

import os
import subprocess
import sys
import time
import zipfile
import pandas as pd
import torch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

KAGGLE_BIN = r"e:\LL\.venv\Scripts\kaggle.exe"
ENV = dict(os.environ, KAGGLE_CONFIG_DIR=r"e:\LL\.kaggle")
KERNEL_SLUG = "vidyasagar7778878/run-parler-pilot-from-vs-code"
OUT_DIR = r"e:\LL\data\processed\dac_output"
TOKENS_DIR = r"e:\LL\data\processed\dac_tokens"
METADATA_CSV = r"e:\LL\data\processed\metadata_descriptions.csv"

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TOKENS_DIR, exist_ok=True)

print("=" * 75)
print(f"MONITORING KAGGLE DAC EXTRACTION: {KERNEL_SLUG}")
print("=" * 75)

t_start = time.time()
last_status = ""

while True:
    res = subprocess.run([KAGGLE_BIN, "kernels", "status", KERNEL_SLUG], capture_output=True, text=True, env=ENV)
    status_str = res.stdout.strip()
    
    if status_str != last_status:
        elapsed = time.time() - t_start
        print(f"[{elapsed:5.1f}s] Kernel Status: {status_str}")
        last_status = status_str

    if "COMPLETE" in status_str:
        print("\n Kernel execution completed successfully!")
        break
    elif "ERROR" in status_str:
        print("\n Kernel reported ERROR during execution!")
        # Fetch log to see what failed
        subprocess.run([KAGGLE_BIN, "kernels", "output", KERNEL_SLUG, "-p", OUT_DIR, "--force"], capture_output=True, env=ENV)
        sys.exit(1)
    
    time.sleep(15)

# Download outputs
print(f"\nDownloading kernel outputs to {OUT_DIR} ...")
res_out = subprocess.run([KAGGLE_BIN, "kernels", "output", KERNEL_SLUG, "-p", OUT_DIR, "--force"], capture_output=True, text=True, env=ENV)
print(res_out.stdout)

# Check for dac_tokens.zip
zip_path = os.path.join(OUT_DIR, "dac_tokens.zip")
if not os.path.exists(zip_path):
    print(f"ERROR: Expected {zip_path} not found in output!")
    print("Files in OUT_DIR:", os.listdir(OUT_DIR))
    sys.exit(1)

print(f"Unpacking {zip_path} ({os.path.getsize(zip_path) / (1024**2):.2f} MB) into {TOKENS_DIR} ...")
with zipfile.ZipFile(zip_path, "r") as zf:
    zf.extractall(TOKENS_DIR)

extracted_files = [f for f in os.listdir(TOKENS_DIR) if f.endswith(".pt")]
print(f"Extracted {len(extracted_files):,} token files into {TOKENS_DIR}")

# Parity Verification
print("\n" + "=" * 75)
print("PHASE 4 TOKEN PARITY & INTEGRITY VERIFICATION")
print("=" * 75)

df_meta = pd.read_csv(METADATA_CSV, sep="|")
print(f"Loaded {METADATA_CSV}: {len(df_meta):,} rows.")

missing = []
valid_count = 0
total_dur = 0.0

for idx, row in df_meta.iterrows():
    base_name = os.path.splitext(os.path.basename(row["audio_path"]))[0]
    token_file = os.path.join(TOKENS_DIR, f"{base_name}.pt")
    if not os.path.exists(token_file):
        missing.append(base_name)
    else:
        valid_count += 1

print(f"Total Clips in Manifest : {len(df_meta):,}")
print(f"Valid Extracted Tokens  : {valid_count:,}")
print(f"Missing Token Files     : {len(missing)}")

if missing:
    print(f"ERROR: {len(missing)} missing token files! First 5: {missing[:5]}")
    sys.exit(1)

# Sample tensor integrity check
import random
random.seed(42)
sample_basenames = random.sample(df_meta["audio_path"].tolist(), min(50, len(df_meta)))
print(f"\nChecking tensor shapes and dtypes on {len(sample_basenames)} random samples...")

shape_checked = 0
for rel in sample_basenames:
    b = os.path.splitext(os.path.basename(rel))[0]
    t = torch.load(os.path.join(TOKENS_DIR, f"{b}.pt"), map_location="cpu")
    assert t.dim() == 2, f"Expected 2D tensor, got {t.shape}"
    assert t.shape[1] == 9, f"Expected 9 codebooks, got {t.shape[1]}"
    assert t.dtype == torch.int16, f"Expected torch.int16, got {t.dtype}"
    assert t.min() >= 0 and t.max() < 1024, f"Codebook range out of [0, 1023]: {t.min()} - {t.max()}"
    shape_checked += 1

print(f" Verified {shape_checked} sample tensors: all shape (seq_len, 9), dtype torch.int16, codebook range [0, 1023].")
print("\n PHASE 4 DAC AUDIO TOKEN EXTRACTION IS 100% COMPLETE AND VERIFIED!")

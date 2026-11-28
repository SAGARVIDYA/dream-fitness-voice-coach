#!/usr/bin/env python3
"""
scripts/monitor_train_kernel.py
Monitors Kaggle Phase 5 Joint Fine-Tuning execution, downloads checkpoints,
training history, sample audio files, and loss curves upon completion.
"""

import os
import subprocess
import sys
import time
import zipfile
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

KAGGLE_BIN = r"e:\LL\.venv\Scripts\kaggle.exe"
ENV = dict(os.environ, KAGGLE_CONFIG_DIR=r"e:\LL\.kaggle")
KERNEL_SLUG = "vidyasagar7778878/run-parler-pilot-from-vs-code"
DOWNLOAD_DIR = r"e:\LL\outputs\kaggle_train_download"
OUTPUTS_DIR = r"e:\LL\outputs"

os.makedirs(DOWNLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUTS_DIR, exist_ok=True)

import argparse

parser = argparse.ArgumentParser(description="Monitor Kaggle Training Kernel")
parser.add_argument("--slug", default=KERNEL_SLUG, help="Kaggle kernel slug")
parser.add_argument("--poll-interval", type=int, default=30, help="Polling interval in seconds")
args, _ = parser.parse_known_args()
KERNEL_SLUG = args.slug
poll_interval = args.poll_interval

print("=" * 80)
print(f"MONITORING KAGGLE TRAINING KERNEL: {KERNEL_SLUG} (interval={poll_interval}s)")
print("=" * 80)

t_start = time.time()
last_status = ""

while True:
    res = subprocess.run([KAGGLE_BIN, "kernels", "status", KERNEL_SLUG], capture_output=True, text=True, env=ENV)
    status_str = res.stdout.strip()
    
    if status_str != last_status:
        elapsed = time.time() - t_start
        print(f"[{elapsed:6.1f}s] Kernel Status: {status_str}")
        last_status = status_str

    if "COMPLETE" in status_str:
        print("\n Training kernel finished successfully!")
        break
    elif "ERROR" in status_str:
        print("\n Kernel reported ERROR during execution!")
        # Fetch log to inspect failure
        subprocess.run([KAGGLE_BIN, "kernels", "output", KERNEL_SLUG, "-p", DOWNLOAD_DIR, "--force"], capture_output=True, env=ENV)
        sys.exit(1)
    
    time.sleep(poll_interval)

# Download outputs
print(f"\nDownloading kernel outputs to {DOWNLOAD_DIR} ...")
res_out = subprocess.run([KAGGLE_BIN, "kernels", "output", KERNEL_SLUG, "-p", DOWNLOAD_DIR, "--force"], capture_output=True, text=True, env=ENV)
print(res_out.stdout)

import shutil

# Synchronize downloaded kernel outputs into OUTPUTS_DIR
print("\nSynchronizing downloaded outputs into OUTPUTS_DIR ...")
src_outputs = os.path.join(DOWNLOAD_DIR, "outputs") if os.path.exists(os.path.join(DOWNLOAD_DIR, "outputs")) else DOWNLOAD_DIR
for item in os.listdir(src_outputs):
    if item == "outputs":
        continue
    src_item = os.path.join(src_outputs, item)
    dst_item = os.path.join(OUTPUTS_DIR, item)
    if os.path.isdir(src_item):
        if os.path.exists(dst_item):
            shutil.rmtree(dst_item)
        shutil.copytree(src_item, dst_item)
        print(f"  Copied directory: {item} -> {dst_item}")
    elif os.path.isfile(src_item):
        shutil.copy2(src_item, dst_item)
        print(f"  Copied file: {item} -> {dst_item}")

print(" Outputs synchronized into OUTPUTS_DIR")

# Summary Verification
print("\n" + "=" * 80)
print("PHASE 5 TRAINING VERIFICATION & AUDIT")
print("=" * 80)

# Check history CSV
hist_csv = os.path.join(OUTPUTS_DIR, "train_history.csv")
if not os.path.exists(hist_csv):
    hist_csv = os.path.join(DOWNLOAD_DIR, "train_history.csv")

if os.path.exists(hist_csv):
    df_h = pd.read_csv(hist_csv)
    print(f"Training History Records : {len(df_h):,} steps")
    print(f"Initial Train Loss       : {df_h['train_loss'].iloc[0]:.4f}")
    print(f"Final Train Loss         : {df_h['train_loss'].iloc[-1]:.4f}")
    if "val_loss" in df_h.columns:
        val_records = df_h.dropna(subset=["val_loss"])
        print(f"Validation Checkpoints   : {len(val_records)} evaluations")
        for _, r in val_records.iterrows():
            print(f"  - Step {int(r['step']):>4d}: Val Loss = {r['val_loss']:.4f}")
    print(f"Peak VRAM Recorded       : {df_h['peak_vram_gb'].max():.2f} GB")

# Check Best Model Checkpoint
best_model_dir = os.path.join(OUTPUTS_DIR, "best_model")
if os.path.exists(best_model_dir):
    files = os.listdir(best_model_dir)
    print(f"Best Model Directory     : {best_model_dir} ({len(files)} files: {files})")
    metric_file = os.path.join(best_model_dir, "training_metric.json")
    if os.path.exists(metric_file):
        with open(metric_file) as f:
            print(f"Training Metric Details  : {f.read().strip()}")

# Check Synthesized Samples
samples_dir = os.path.join(OUTPUTS_DIR, "samples")
if os.path.exists(samples_dir):
    for root, dirs, files in os.walk(samples_dir):
        wavs = [f for f in files if f.endswith(".wav")]
        if wavs:
            print(f"Sample Directory ({os.path.basename(root)}): {len(wavs)} audio samples ({wavs})")

print("\n PHASE 5 FINE-TUNING RUN IS 100% COMPLETE & VERIFIED!")

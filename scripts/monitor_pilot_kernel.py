#!/usr/bin/env python3
"""
scripts/monitor_pilot_kernel.py - Real-time monitoring and log extractor for Kaggle Phase 3 pilot
"""

import os
import re
import sys
import time
from kaggle.api.kaggle_api_extended import KaggleApi

KERNEL_REF = "vidyasagar7778878/indic-parler-tts-pilot-tamil-indian-english"
OUTPUT_DIR = os.path.abspath("outputs/pilot_logs")
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("=" * 75, flush=True)
print("     MONITORING PHASE 3 PILOT KERNEL ON KAGGLE T4/P100 GPU", flush=True)
print("=" * 75, flush=True)
print(f"Kernel Reference : {KERNEL_REF}", flush=True)
print(f"Output Directory : {OUTPUT_DIR}", flush=True)
print("-" * 75, flush=True)

api = KaggleApi()
api.authenticate()

t_start = time.time()
last_status = None
loop_count = 0

while True:
    try:
        session_status = api.kernels_status(KERNEL_REF)
        raw_status = getattr(session_status, "status", session_status)
        status_str = str(raw_status).replace("KernelWorkerStatus.", "")
        failure_msg = getattr(session_status, "failure_message", None) or getattr(session_status, "failureMessage", None)
    except Exception as e:
        status_str = f"CHECK_ERROR ({e})"
        failure_msg = None

    elapsed_m = (time.time() - t_start) / 60.0

    if status_str != last_status or loop_count % 3 == 0:
        print(f"[{elapsed_m:04.1f} min] Kernel Status -> {status_str}", flush=True)
        last_status = status_str

    if status_str in ["COMPLETE", "COMPLETED"]:
        print(f"\n Kernel execution completed successfully in {elapsed_m:.2f} minutes!", flush=True)
        break
    elif status_str in ["ERROR", "CANCELLED", "FAILED"]:
        print(f"\n Kernel execution failed with status: {status_str}!", flush=True)
        if failure_msg:
            print(f"Failure message: {failure_msg}", flush=True)
        break

    loop_count += 1
    time.sleep(20)

# Pull output files and logs
print("\nDownloading kernel logs and outputs to:", OUTPUT_DIR, flush=True)
try:
    outfiles, _ = api.kernels_output(KERNEL_REF, path=OUTPUT_DIR, force=True, quiet=False)
    print(f"Downloaded {len(outfiles)} output files.", flush=True)
except Exception as e:
    print(f"Notice downloading outputs: {e}", flush=True)

# Find and display the log
log_file = None
for f in os.listdir(OUTPUT_DIR):
    if f.endswith(".log"):
        log_file = os.path.join(OUTPUT_DIR, f)
        break

if log_file and os.path.exists(log_file):
    print("\n" + "=" * 75, flush=True)
    print(f"             KERNEL RUN LOG: {os.path.basename(log_file)}", flush=True)
    print("=" * 75, flush=True)
    with open(log_file, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    print(content, flush=True)
    print("=" * 75, flush=True)
else:
    print(f"Warning: Kernel log file not found in {OUTPUT_DIR}.")

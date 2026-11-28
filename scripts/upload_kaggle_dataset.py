#!/usr/bin/env python3
"""
scripts/upload_kaggle_dataset.py - Streamlined upload of clean dataset to Kaggle with workspace tempdir
"""

import os
import sys
import tempfile
import time

# Enforce temp directory on E: drive (144+ GB free) to avoid [Errno 28] on C:
workspace_tmp = os.path.abspath("E:/LL/tmp")
os.makedirs(workspace_tmp, exist_ok=True)
os.environ["TEMP"] = workspace_tmp
os.environ["TMP"] = workspace_tmp
os.environ["TMPDIR"] = workspace_tmp
tempfile.tempdir = workspace_tmp

os.environ["KAGGLE_CONFIG_DIR"] = os.path.abspath("E:/LL/.kaggle")

from kaggle.api.kaggle_api_extended import KaggleApi

print("=" * 70, flush=True)
print("       KAGGLE PRIVATE DATASET UPLOAD (3.99 GB, 5,562 CLIPS)", flush=True)
print("=" * 70, flush=True)
print(f"Workspace Temp Directory : {workspace_tmp}", flush=True)
print(f"Target Processed Folder  : {os.path.abspath('data/processed')}", flush=True)

api = KaggleApi()
api.authenticate()
user = api.config_values.get("username", "vidyasagar7778878")
slug = "indic-parler-tts-clean-subset"
ref = f"{user}/{slug}"

print(f"Authenticated Kaggle User: {user}", flush=True)
print(f"Target Dataset Reference : {ref}", flush=True)
print("-" * 70, flush=True)

folder = os.path.abspath("data/processed")
t_start = time.time()

try:
    print(f"Starting zip compression and chunked upload for {folder} ...", flush=True)
    res = api.dataset_create_new(
        folder=folder,
        public=False,
        quiet=False,
        dir_mode="zip",
    )
    elapsed = time.time() - t_start
    print(f"\n Dataset created successfully in {elapsed/60:.2f} minutes!", flush=True)
    print(f"Response: {res}", flush=True)
except Exception as e:
    print(f"\n Exception during dataset creation: {e}", flush=True)
    sys.exit(1)

# Clean up temp zip
for f in os.listdir(workspace_tmp):
    try:
        p = os.path.join(workspace_tmp, f)
        if os.path.isfile(p):
            os.remove(p)
        elif os.path.isdir(p):
            import shutil
            shutil.rmtree(p, ignore_errors=True)
    except Exception:
        pass

# Polling status until ready
print("\nPolling dataset status until 'ready' on Kaggle...", flush=True)
for attempt in range(60):
    try:
        status_res = api.dataset_status(ref)
        print(f"  [{attempt+1:02d}/60] Dataset Status: {status_res}", flush=True)
        if str(status_res).lower() == "ready":
            print(f"\n SUCCESS: Dataset {ref} is READY on Kaggle!", flush=True)
            sys.exit(0)
    except Exception as e:
        print(f"  [{attempt+1:02d}/60] Checking status notice: {e}", flush=True)
    time.sleep(15)

print("\n Notice: Polling timed out. Check status on Kaggle web console.")

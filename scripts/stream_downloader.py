#!/usr/bin/env python3
"""
scripts/stream_downloader.py - Direct Streaming Downloader for Kaggle Model
Streams the 3.75 GB model.safetensors directly to disk in 4 MB chunks with zero memory overhead.
"""

import os
os.environ["KAGGLE_CONFIG_DIR"] = r"e:\LL\.kaggle"

import sys
import time
import requests
from kaggle.api.kaggle_api_extended import KaggleApi
from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest

CHUNK_SIZE = 4 * 1024 * 1024  # 4 MB chunks

def get_model_url():
    api = KaggleApi()
    api.authenticate()
    with api.build_kaggle_client() as kaggle:
        req = ApiListKernelSessionOutputRequest()
        req.user_name = "vidyasagar7778878"
        req.kernel_slug = "run-parler-pilot-from-vs-code"
        res = kaggle.kernels.kernels_api_client.list_kernel_session_output(req)
        for f in res.files:
            if f.file_name == "outputs/best_model/model.safetensors":
                return f.url
    raise RuntimeError("Could not find outputs/best_model/model.safetensors in kernel output!")

def main():
    print("=" * 75)
    print("      DIRECT STREAMING KAGGLE MODEL DOWNLOADER")
    print("=" * 75)

    out_file = r"e:\LL\outputs\best_model\model.safetensors"
    part_file = out_file + ".downloading"
    os.makedirs(os.path.dirname(out_file), exist_ok=True)

    print("Fetching signed download URL from Kaggle API...")
    url = get_model_url()

    print("Connecting to storage stream...")
    t0 = time.time()
    last_print = t0
    total_downloaded = 0

    with requests.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        total_size = int(resp.headers.get("Content-Length", 3751321772))
        print(f"Total Model Size: {total_size:,} bytes ({total_size / (1024**3):.2f} GB)")

        with open(part_file, "wb") as f:
            for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
                if chunk:
                    f.write(chunk)
                    total_downloaded += len(chunk)
                    now = time.time()
                    if now - last_print >= 5.0 or total_downloaded == total_size:
                        elapsed = now - t0
                        speed = (total_downloaded / (1024 * 1024)) / elapsed if elapsed > 0 else 0
                        pct = (total_downloaded / total_size) * 100
                        mb_done = total_downloaded / (1024 * 1024)
                        mb_total = total_size / (1024 * 1024)
                        print(f"[{elapsed:5.1f}s] {mb_done:7.1f} / {mb_total:.1f} MB ({pct:5.1f}%) @ {speed:5.2f} MB/s")
                        sys.stdout.flush()
                        last_print = now

    print(f"\nDownload finished in {time.time() - t0:.1f}s! Verifying size...")
    actual_size = os.path.getsize(part_file)
    if actual_size != total_size:
        raise ValueError(f"Size mismatch: expected {total_size}, got {actual_size} bytes!")

    if os.path.exists(out_file):
        os.remove(out_file)
    os.rename(part_file, out_file)
    print(f"SUCCESS: Saved verified model to {out_file} ({actual_size:,} bytes)!")

if __name__ == "__main__":
    main()

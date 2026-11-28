#!/usr/bin/env python3
"""
scripts/fast_downloader.py - High-Speed Multi-Threaded Model Downloader
Downloads large files from Kaggle signed URLs in parallel byte ranges.
"""

import os
os.environ["KAGGLE_CONFIG_DIR"] = r"e:\LL\.kaggle"

import shutil
import sys
import time
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from kaggle.api.kaggle_api_extended import KaggleApi
from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest

CHUNK_SIZE = 128 * 1024 * 1024  # 128 MB per part
NUM_WORKERS = 6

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

def download_range(url, start, end, part_path, max_retries=10):
    for attempt in range(1, max_retries + 1):
        try:
            headers = {"Range": f"bytes={start}-{end}"}
            resp = requests.get(url, headers=headers, stream=True, timeout=60)
            resp.raise_for_status()
            with open(part_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)
            # Verify part size
            actual_size = os.path.getsize(part_path)
            expected_size = end - start + 1
            if actual_size == expected_size:
                return True
            print(f"Warning: Part {part_path} size mismatch ({actual_size}/{expected_size}), retrying...")
        except Exception as e:
            if attempt == max_retries:
                raise
            time.sleep(2 * attempt)
    return False

def main():
    print("=" * 75)
    print("      FAST MULTI-THREADED KAGGLE MODEL DOWNLOADER")
    print("=" * 75)

    out_file = r"e:\LL\outputs\best_model\model.safetensors"
    parts_dir = r"e:\LL\outputs\model_parts"
    os.makedirs(parts_dir, exist_ok=True)
    os.makedirs(os.path.dirname(out_file), exist_ok=True)

    print("Fetching signed download URL from Kaggle...")
    url = get_model_url()
    
    # Get total file size
    h = requests.head(url, timeout=30)
    total_size = int(h.headers.get("Content-Length", 0))
    print(f"Target File Size: {total_size:,} bytes ({total_size / 1024**3:.2f} GB)")

    # Calculate ranges
    ranges = []
    start = 0
    part_idx = 0
    while start < total_size:
        end = min(start + CHUNK_SIZE - 1, total_size - 1)
        part_path = os.path.join(parts_dir, f"part_{part_idx:04d}.bin")
        ranges.append((part_idx, start, end, part_path))
        start = end + 1
        part_idx += 1

    print(f"Divided into {len(ranges)} parts of {CHUNK_SIZE // (1024*1024)} MB each across {NUM_WORKERS} threads.")

    # Check already completed parts
    needed_ranges = []
    for pidx, s, e, ppath in ranges:
        if os.path.exists(ppath) and os.path.getsize(ppath) == (e - s + 1):
            continue
        needed_ranges.append((pidx, s, e, ppath))

    already_done = len(ranges) - len(needed_ranges)
    print(f"Already downloaded parts: {already_done}/{len(ranges)}")

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
        future_to_part = {
            executor.submit(download_range, url, s, e, ppath): pidx
            for pidx, s, e, ppath in needed_ranges
        }

        completed = already_done
        for future in as_completed(future_to_part):
            pidx = future_to_part[future]
            try:
                future.result()
                completed += 1
                pct = completed / len(ranges) * 100
                elapsed = time.time() - t0
                print(f"[{completed:02d}/{len(ranges):02d}] ({pct:5.1f}%) Downloaded Part {pidx:02d} in {elapsed:.1f}s")
            except Exception as exc:
                print(f"Part {pidx} failed: {exc}")
                sys.exit(1)

    print("\nAll parts downloaded! Assembling final model.safetensors...")
    temp_target = out_file + ".assembling"
    with open(temp_target, "wb") as outfile:
        for pidx, s, e, ppath in ranges:
            with open(ppath, "rb") as pf:
                shutil.copyfileobj(pf, outfile, length=16 * 1024 * 1024)
            print(f"  Merged part {pidx:02d}")

    if os.path.exists(out_file):
        os.remove(out_file)
    os.rename(temp_target, out_file)
    final_size = os.path.getsize(out_file)
    print(f"\nSUCCESS! Assembled {out_file}: {final_size:,} bytes ({final_size / 1024**3:.2f} GB) in {time.time() - t0:.1f}s!")

    # Cleanup parts
    for _, _, _, ppath in ranges:
        try:
            os.remove(ppath)
        except OSError:
            pass
    try:
        os.rmdir(parts_dir)
    except OSError:
        pass
    print("Temporary parts cleaned up.")

if __name__ == "__main__":
    main()

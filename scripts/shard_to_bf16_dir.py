#!/usr/bin/env python3
"""
Convert all shards from outputs/best_model to outputs/best_model_bf16 safely.
"""

import gc
import glob
import json
import os
import shutil
import sys
import time
import traceback

import safetensors.torch
import torch

SRC_DIR = "outputs/best_model"
DST_DIR = "outputs/best_model_bf16"

def main():
    os.makedirs(DST_DIR, exist_ok=True)

    # 1. Copy config and tokenizer files
    for fname in os.listdir(SRC_DIR):
        if fname.endswith((".json", ".model", ".txt")):
            src_f = os.path.join(SRC_DIR, fname)
            dst_f = os.path.join(DST_DIR, fname)
            shutil.copy2(src_f, dst_f)
            print(f"Copied {fname}")

    # Update config.json in DST_DIR
    cfg_path = os.path.join(DST_DIR, "config.json")
    if os.path.exists(cfg_path):
        with open(cfg_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        cfg["torch_dtype"] = "bfloat16"
        with open(cfg_path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        print("Set torch_dtype = 'bfloat16' in config.json")

    # 2. Convert each shard
    shards = sorted(glob.glob(os.path.join(SRC_DIR, "model-*.safetensors")))
    print(f"\nFound {len(shards)} shards to process...")

    total_orig = 0
    total_new = 0
    t0 = time.time()

    for i, src_shard in enumerate(shards, 1):
        base = os.path.basename(src_shard)
        dst_shard = os.path.join(DST_DIR, base)

        orig_sz = os.path.getsize(src_shard)
        total_orig += orig_sz
        print(f"[{i}/{len(shards)}] Converting {base} ({orig_sz // (1024*1024)} MB)...")

        try:
            sd = safetensors.torch.load_file(src_shard, device="cpu")
            converted = {k: v.bfloat16() if v.is_floating_point() else v for k, v in sd.items()}
            del sd
            gc.collect()

            safetensors.torch.save_file(converted, dst_shard, metadata={"format": "pt"})
            new_sz = os.path.getsize(dst_shard)
            total_new += new_sz
            del converted
            gc.collect()
            print(f"    Done -> {base}: {new_sz // (1024*1024)} MB")
        except Exception as e:
            print(f"    ERROR on {base}: {e}")
            traceback.print_exc()
            sys.exit(1)

    # Update total_size in index.json
    idx_path = os.path.join(DST_DIR, "model.safetensors.index.json")
    if os.path.exists(idx_path):
        with open(idx_path, "r", encoding="utf-8") as f:
            idx_data = json.load(f)
        if "metadata" in idx_data:
            idx_data["metadata"]["total_size"] = total_new
            with open(idx_path, "w", encoding="utf-8") as f:
                json.dump(idx_data, f, indent=2)
            print("Updated index metadata total_size:", total_new)

    print(f"\nAll shards converted in {time.time() - t0:.1f}s! Total bf16 size: {total_new // (1024*1024)} MB")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Convert safetensors shards in outputs/best_model to bfloat16.
Shrinks total model size from 3.75 GB to 1.87 GB and reduces peak memory allocation
so that it comfortably loads on Windows without hitting the pagefile commit limit.
"""

import gc
import glob
import json
import os
import sys
import time

import safetensors.torch
import torch

MODEL_DIR = "outputs/best_model"

def main():
    shards = sorted(glob.glob(os.path.join(MODEL_DIR, "model-*.safetensors")))
    print(f"Found {len(shards)} shards to convert in {MODEL_DIR}...")
    t0 = time.time()
    total_orig_bytes = 0
    total_new_bytes = 0

    for i, shard_path in enumerate(shards, 1):
        orig_size = os.path.getsize(shard_path)
        total_orig_bytes += orig_size
        print(f"[{i}/{len(shards)}] Converting {os.path.basename(shard_path)} ({orig_size // (1024*1024)} MB)...")

        # Load shard
        state_dict = safetensors.torch.load_file(shard_path, device="cpu")

        # Convert float tensors to bfloat16
        converted = {}
        for k, v in state_dict.items():
            if v.is_floating_point():
                converted[k] = v.bfloat16()
            else:
                converted[k] = v

        del state_dict
        gc.collect()

        # Save to temporary file then atomically replace
        temp_path = shard_path + ".bf16.tmp"
        safetensors.torch.save_file(converted, temp_path)
        new_size = os.path.getsize(temp_path)
        total_new_bytes += new_size

        del converted
        gc.collect()

        os.replace(temp_path, shard_path)
        print(f"    Done: {new_size // (1024*1024)} MB (-{round((1 - new_size/orig_size)*100, 1)}%)")

    # Update config.json to reflect bfloat16
    config_path = os.path.join(MODEL_DIR, "config.json")
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        cfg["torch_dtype"] = "bfloat16"
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        print("Updated config.json: torch_dtype = 'bfloat16'")

    # Update model.safetensors.index.json total_size metadata
    index_path = os.path.join(MODEL_DIR, "model.safetensors.index.json")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            idx_data = json.load(f)
        if "metadata" in idx_data and "total_size" in idx_data["metadata"]:
            idx_data["metadata"]["total_size"] = total_new_bytes
            with open(index_path, "w", encoding="utf-8") as f:
                json.dump(idx_data, f, indent=2)
            print("Updated model.safetensors.index.json: total_size =", total_new_bytes)

    elapsed = time.time() - t0
    print(f"\nSuccessfully converted all shards in {elapsed:.1f}s!")
    print(f"Total size reduced: {total_orig_bytes // (1024*1024)} MB -> {total_new_bytes // (1024*1024)} MB")

if __name__ == "__main__":
    main()

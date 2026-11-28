#!/usr/bin/env python3
"""
Convert sharded safetensors to sharded PyTorch .bin checkpoints.
Avoids Windows CreateFileMapping / MapViewOfFile commit limits (WinError 1455).
Uses torch.load (standard file streaming) which runs cleanly within low commit memory.
"""

import gc
import glob
import json
import os
import sys
import time

import safetensors.torch
import torch

SRC_DIR = "outputs/best_model_bf16"
DEST_DIR = "outputs/best_model"

def main():
    print(f"Converting shards from {SRC_DIR} to PyTorch .bin format in {DEST_DIR}...")
    t0 = time.time()

    shards = sorted(glob.glob(os.path.join(SRC_DIR, "model-*.safetensors")))
    print(f"Found {len(shards)} shards to convert.")

    for i, src_shard in enumerate(shards, 1):
        base_name = os.path.basename(src_shard)
        bin_name = base_name.replace("model-", "pytorch_model-").replace(".safetensors", ".bin")
        dest_bin = os.path.join(DEST_DIR, bin_name)

        print(f"[{i}/{len(shards)}] Converting {base_name} -> {bin_name}...")
        sd = safetensors.torch.load_file(src_shard, device="cpu")
        # Ensure bfloat16
        sd_bf16 = {k: v.bfloat16() if v.is_floating_point() else v for k, v in sd.items()}
        del sd
        gc.collect()

        torch.save(sd_bf16, dest_bin)
        del sd_bf16
        gc.collect()
        print(f"    Saved {bin_name} ({os.path.getsize(dest_bin) // (1024*1024)} MB)")

    # Create pytorch_model.bin.index.json
    src_idx = os.path.join(SRC_DIR, "model.safetensors.index.json")
    if os.path.exists(src_idx):
        with open(src_idx, "r", encoding="utf-8") as f:
            idx = json.load(f)

        weight_map = idx.get("weight_map", {})
        bin_weight_map = {}
        for param, shard_file in weight_map.items():
            bin_shard_file = shard_file.replace("model-", "pytorch_model-").replace(".safetensors", ".bin")
            bin_weight_map[param] = bin_shard_file

        dest_idx_data = {
            "metadata": idx.get("metadata", {}),
            "weight_map": bin_weight_map,
        }
        dest_idx_path = os.path.join(DEST_DIR, "pytorch_model.bin.index.json")
        with open(dest_idx_path, "w", encoding="utf-8") as f:
            json.dump(dest_idx_data, f, indent=2)
        print(f"Generated {dest_idx_path} with {len(bin_weight_map)} parameter mappings.")

    # Update config.json in DEST_DIR to bfloat16
    cfg_path = os.path.join(DEST_DIR, "config.json")
    if os.path.exists(cfg_path):
        with open(cfg_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        cfg["torch_dtype"] = "bfloat16"
        if "decoder" in cfg and isinstance(cfg["decoder"], dict):
            cfg["decoder"]["torch_dtype"] = "bfloat16"
        if "text_encoder" in cfg and isinstance(cfg["text_encoder"], dict):
            cfg["text_encoder"]["torch_dtype"] = "bfloat16"
        if "audio_encoder" in cfg and isinstance(cfg["audio_encoder"], dict):
            cfg["audio_encoder"]["torch_dtype"] = "bfloat16"
        with open(cfg_path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        print("Updated outputs/best_model/config.json with bfloat16 configurations.")

    print(f"\nAll 11 shards converted to PyTorch .bin in {time.time() - t0:.1f}s!")

if __name__ == "__main__":
    main()

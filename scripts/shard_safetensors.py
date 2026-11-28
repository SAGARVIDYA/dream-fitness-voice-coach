#!/usr/bin/env python3
"""
scripts/shard_safetensors.py - Shard large safetensors file into small <= 350 MB chunks
Uses zero-copy frombuffer and immediate garbage collection to keep RAM usage under 400 MB.
"""

import gc
import json
import os
import struct
import time
import torch
from safetensors.torch import save_file

DTYPE_MAP = {
    "F32": torch.float32,
    "F16": torch.float16,
    "BF16": torch.bfloat16,
    "I64": torch.int64,
    "I32": torch.int32,
    "I16": torch.int16,
    "I8": torch.int8,
    "U8": torch.uint8,
    "BOOL": torch.bool,
}

def shard_model(model_dir="outputs/best_model", max_shard_size_mb=350):
    src_file = os.path.join(model_dir, "model.safetensors")
    if not os.path.exists(src_file):
        raise FileNotFoundError(f"Source file {src_file} not found!")

    total_file_size = os.path.getsize(src_file)
    print(f"Reading safetensors header from {src_file} ({total_file_size:,} bytes)...")

    with open(src_file, "rb") as f:
        header_len = struct.unpack("<Q", f.read(8))[0]
        header = json.loads(f.read(header_len).decode("utf-8"))

    metadata = header.pop("__metadata__", {})
    tensor_names = list(header.keys())
    data_start = 8 + header_len
    print(f"Total Tensors: {len(tensor_names)} | Data Start Offset: {data_start}")

    # Determine Shards
    shards = []
    current_shard = []
    current_bytes = 0
    max_bytes = max_shard_size_mb * 1024 * 1024

    for name in tensor_names:
        info = header[name]
        start_off, end_off = info["data_offsets"]
        tensor_bytes = end_off - start_off

        # Isolate massive individual tensors (like embed_prompts >= 300MB) in their own shard
        if tensor_bytes >= max_bytes:
            if current_shard:
                shards.append(current_shard)
                current_shard = []
                current_bytes = 0
            shards.append([(name, info)])
            continue

        if current_shard and (current_bytes + tensor_bytes > max_bytes):
            shards.append(current_shard)
            current_shard = [(name, info)]
            current_bytes = tensor_bytes
        else:
            current_shard.append((name, info))
            current_bytes += tensor_bytes

    if current_shard:
        shards.append(current_shard)

    num_shards = len(shards)
    print(f"Splitting into {num_shards} shards of <= {max_shard_size_mb} MB each...")

    weight_map = {}
    f_src = open(src_file, "rb")

    for shard_idx, shard_items in enumerate(shards, 1):
        shard_filename = f"model-{shard_idx:05d}-of-{num_shards:05d}.safetensors"
        shard_path = os.path.join(model_dir, shard_filename)
        print(f"\nProcessing Shard {shard_idx}/{num_shards}: {shard_filename} ({len(shard_items)} tensors)...")

        shard_tensors = {}
        for name, info in shard_items:
            weight_map[name] = shard_filename
            start_off, end_off = info["data_offsets"]
            length = end_off - start_off

            f_src.seek(data_start + start_off)
            raw = f_src.read(length)

            dt = DTYPE_MAP.get(info["dtype"], torch.float32)
            tensor = torch.frombuffer(raw, dtype=dt).reshape(info["shape"])
            shard_tensors[name] = tensor

        save_file(shard_tensors, shard_path, metadata=metadata)
        actual_size = os.path.getsize(shard_path)
        print(f"  Saved {shard_filename}: {actual_size:,} bytes ({actual_size / 1024**2:.1f} MB)")

        del shard_tensors
        gc.collect()

    f_src.close()

    # Save index.json
    index_data = {
        "metadata": {"total_size": total_file_size},
        "weight_map": weight_map,
    }
    index_path = os.path.join(model_dir, "model.safetensors.index.json")
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index_data, f, indent=2)
    print(f"\nSaved sharding index to {index_path} ({len(weight_map)} entries)")

    # Remove single massive model.safetensors so transformers loads shards
    backup_file = os.path.join(model_dir, "model.safetensors.unsharded")
    if os.path.exists(src_file):
        os.rename(src_file, backup_file)
        print(f"Renamed unsharded model.safetensors -> model.safetensors.unsharded")

    print("\nSharding completed successfully!")

if __name__ == "__main__":
    shard_model()

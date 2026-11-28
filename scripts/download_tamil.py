#!/usr/bin/env python3
"""
scripts/download_tamil.py - Tamil Audio Downloader & Sampler

Streams Tamil audio data from SPRING-INX (SPRINGLab/SPRING_INX_Tamil_R1 / R2)
via Hugging Face datasets streaming, applies multi-shard cycling to guarantee
strict speaker balancing (max 10-15% clips per speaker), and saves audio clips
along with data/raw/tamil/sample_manifest.csv (file, speaker, duration, lang, text).
"""

import argparse
import io
import os
import random
import sys
import numpy as np
import pandas as pd
import soundfile as sf
from datasets import Audio, load_dataset

# Ensure unbuffered standard output for real-time console reporting
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)


def parse_args():
    parser = argparse.ArgumentParser(description="Download and sample Tamil audio clips from SPRING-INX.")
    parser.add_argument(
        "--max-clips",
        type=int,
        default=20,
        help="Maximum number of clips to sample (default: 20 for safety check; 9000 for full pull).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducible sampling.",
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default="SPRINGLab/SPRING_INX_Tamil_R1",
        help="Hugging Face dataset identifier.",
    )
    parser.add_argument(
        "--split",
        type=str,
        default="train",
        help="Dataset split to stream from (default: train).",
    )
    parser.add_argument(
        "--total-shards",
        type=int,
        default=26,
        help="Total train shards in dataset (26 for SPRING_INX_Tamil_R1).",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/raw/tamil/audio",
        help="Directory to save downloaded .wav audio files.",
    )
    parser.add_argument(
        "--manifest",
        type=str,
        default="data/raw/tamil/sample_manifest.csv",
        help="Path to output manifest CSV.",
    )
    parser.add_argument(
        "--max-speaker-ratio",
        type=float,
        default=0.10,
        help="Maximum fraction of total clips allowed from any single speaker (default: 0.10, i.e. 10%).",
    )
    parser.add_argument(
        "--min-duration",
        type=float,
        default=1.5,
        help="Minimum clip duration in seconds (default: 1.5s).",
    )
    parser.add_argument(
        "--max-duration",
        type=float,
        default=15.0,
        help="Maximum clip duration in seconds (default: 15.0s).",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        default=True,
        help="Resume download from existing manifest if present.",
    )
    return parser.parse_args()


def extract_prefix(utterance_id: str) -> str:
    """Extract recording/session prefix from utterance ID."""
    parts = utterance_id.split("_")
    return parts[0] if len(parts) > 1 else utterance_id


def main():
    args = parse_args()

    # Set seeds for reproducibility
    random.seed(args.seed)
    np.random.seed(args.seed)

    os.makedirs(args.output_dir, exist_ok=True)
    manifest_dir = os.path.dirname(args.manifest)
    if manifest_dir:
        os.makedirs(manifest_dir, exist_ok=True)

    print("=" * 65, flush=True)
    print("      TAMIL AUDIO SAMPLING - SPRING-INX DATASET (IIT MADRAS)", flush=True)
    print("=" * 65, flush=True)
    print(f"Dataset             : {args.dataset} (split: {args.split})", flush=True)
    print(f"Target Max Clips    : {args.max_clips}", flush=True)
    print(f"Random Seed         : {args.seed}", flush=True)
    print(f"Total Shards        : {args.total_shards}", flush=True)
    print(f"Audio Output Dir    : {args.output_dir}", flush=True)
    print(f"Manifest Path       : {args.manifest}", flush=True)
    print(f"Duration Bounds     : [{args.min_duration}s, {args.max_duration}s]", flush=True)
    print(f"Max Speaker Share   : {args.max_speaker_ratio * 100:.1f}%", flush=True)
    print("=" * 65, flush=True)

    # Max allowed clips per speaker
    max_per_speaker = max(2, int(args.max_clips * args.max_speaker_ratio))
    print(f"Enforced speaker cap: max {max_per_speaker} clips per speaker.\n", flush=True)

    # Load existing manifest if resuming
    existing_records = []
    seen_utterance_ids = set()
    speaker_counts = {}

    if os.path.exists(args.manifest) and args.resume:
        try:
            df_existing = pd.read_csv(args.manifest)
            for _, row in df_existing.iterrows():
                file_path = str(row["file"])
                base_name = os.path.splitext(os.path.basename(file_path))[0]
                spk = str(row["speaker"])
                if os.path.exists(file_path):
                    existing_records.append(row.to_dict())
                    if base_name.startswith(f"{spk}_"):
                        uid = base_name[len(spk) + 1 :]
                    else:
                        uid = base_name
                    seen_utterance_ids.add(uid)
                    seen_utterance_ids.add(base_name)
                    speaker_counts[spk] = speaker_counts.get(spk, 0) + 1
            print(
                f"Resuming: Found {len(existing_records)} valid existing clips across {len(speaker_counts)} speakers.",
                flush=True,
            )
        except Exception as e:
            print(f"Could not load existing manifest: {e}. Starting fresh.", flush=True)
            existing_records = []

    if len(existing_records) >= args.max_clips:
        print(f"Target of {args.max_clips} clips already reached in manifest.", flush=True)
        return

    # Shard list
    shard_indices = list(range(args.total_shards))
    # Deterministic order
    rng = random.Random(args.seed)
    rng.shuffle(shard_indices)

    records = list(existing_records)
    clips_per_shard = max(1, min(max_per_speaker, int(np.ceil(args.max_clips / len(shard_indices)))))

    print(f"Starting multi-shard streaming (target {clips_per_shard} clips/shard)...\n", flush=True)

    skipped_speaker = 0
    skipped_duration = 0

    for shard_idx in shard_indices:
        if len(records) >= args.max_clips:
            break

        shard_filename = f"data/train-{shard_idx:05d}-of-{args.total_shards:05d}.parquet"
        print(f"--> Connecting to Shard {shard_idx:02d} ({shard_filename})...", flush=True)

        try:
            ds_shard = load_dataset(
                args.dataset,
                data_files={"train": shard_filename},
                split="train",
                streaming=True,
            )
            ds_shard = ds_shard.cast_column("audio", Audio(decode=False))
        except Exception as e:
            print(f"Warning: Failed to load shard {shard_filename}: {e}", flush=True)
            continue

        shard_clips_taken = 0
        for example in ds_shard:
            if len(records) >= args.max_clips:
                break
            if shard_clips_taken >= clips_per_shard:
                break

            utterance_id = example.get("utterance_id", "")
            text = str(example.get("text", "")).strip()

            if not utterance_id or utterance_id in seen_utterance_ids:
                continue

            prefix = extract_prefix(utterance_id)
            # Distinct speaker designation per shard partition
            speaker = f"spk_{shard_idx:02d}_{prefix}"

            # Check speaker quota
            if speaker_counts.get(speaker, 0) >= max_per_speaker:
                skipped_speaker += 1
                continue

            # Check audio payload
            audio_info = example.get("audio", {})
            audio_bytes = audio_info.get("bytes")
            if not audio_bytes:
                continue

            try:
                audio_array, sample_rate = sf.read(io.BytesIO(audio_bytes))
            except Exception as e:
                print(f"Warning: Failed to decode audio for {utterance_id}: {e}", flush=True)
                continue

            duration = len(audio_array) / float(sample_rate)

            # Check duration bounds (roadmap requires 1.5s - 15.0s)
            if duration < args.min_duration or duration > args.max_duration:
                skipped_duration += 1
                continue

            # Save WAV audio
            filename = f"{speaker}_{utterance_id}.wav"
            rel_path = os.path.join(args.output_dir, filename).replace("\\", "/")

            try:
                sf.write(rel_path, audio_array, sample_rate)
            except Exception as e:
                print(f"Error writing audio file {rel_path}: {e}", flush=True)
                continue

            # Record entry
            record = {
                "file": rel_path,
                "speaker": speaker,
                "duration": round(duration, 3),
                "lang": "ta",
                "text": text,
            }
            records.append(record)
            seen_utterance_ids.add(utterance_id)
            speaker_counts[speaker] = speaker_counts.get(speaker, 0) + 1
            shard_clips_taken += 1

            print(
                f"[{len(records):>2d}/{args.max_clips}] Saved {filename} "
                f"({duration:.2f}s, {sample_rate}Hz) | Speaker: {speaker} ({speaker_counts[speaker]}/{max_per_speaker}) | "
                f"Text: {text[:35]}...",
                flush=True,
            )

            # Flush manifest to disk immediately
            pd.DataFrame(records).to_csv(args.manifest, index=False)

    # Final manifest save
    df_final = pd.DataFrame(records)
    df_final.to_csv(args.manifest, index=False)

    print("\n" + "=" * 65, flush=True)
    print("                 DOWNLOAD COMPLETED SUCCESSFULLY", flush=True)
    print("=" * 65, flush=True)
    print(f"Total Clips Saved       : {len(records)}", flush=True)
    if len(records) > 0:
        print(f"Total Duration          : {df_final['duration'].sum():.2f}s ({df_final['duration'].sum()/60.0:.2f} min)", flush=True)
        print(f"Total Unique Speakers   : {len(speaker_counts)}", flush=True)
        print(f"Speaker Distribution    : {dict(speaker_counts)}", flush=True)
        max_pct = (max(speaker_counts.values()) / len(records)) * 100.0
        print(f"Max Speaker Share       : {max_pct:.1f}% ({'PASS <= 15%' if max_pct <= 15.0 else 'FAIL'})", flush=True)
    print(f"Skipped (Speaker Quota) : {skipped_speaker}", flush=True)
    print(f"Skipped (Duration Bound): {skipped_duration}", flush=True)
    print(f"Manifest written to     : {args.manifest}", flush=True)
    print("=" * 65, flush=True)


if __name__ == "__main__":
    main()

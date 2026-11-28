#!/usr/bin/env python3
"""
scripts/download_english.py - Indian English Audio Downloader & Multi-Shard Sampler

Samples Indian English speech clips from SPICOR TTS_1.0 / IndicTTS-English (CC BY 4.0)
via Hugging Face datasets streaming, applies multi-shard balanced sampling and speaker capping,
and saves audio clips to data/raw/english/audio/ with data/raw/english/sample_manifest.csv.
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
    parser = argparse.ArgumentParser(description="Download and sample Indian English audio clips.")
    parser.add_argument(
        "--max-clips",
        type=int,
        default=20,
        help="Maximum clips to sample (default: 20 for safety check; 3800 for full pull).",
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
        default="shiprocket-ai/IISc_SPICOR_Data",
        help="Primary Hugging Face dataset identifier (SPICOR TTS_1.0).",
    )
    parser.add_argument(
        "--fallback-dataset",
        type=str,
        default="SPRINGLab/IndicTTS-English",
        help="Fallback open Indian English TTS dataset (28 train parquet shards).",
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
        default=28,
        help="Total train parquet shards in open Indian English corpus (default: 28).",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/raw/english/audio",
        help="Directory to save downloaded .wav audio files.",
    )
    parser.add_argument(
        "--manifest",
        type=str,
        default="data/raw/english/sample_manifest.csv",
        help="Path to output manifest CSV.",
    )
    parser.add_argument(
        "--max-speaker-ratio",
        type=float,
        default=0.25,
        help="Maximum fraction of total clips allowed from any single speaker (default: 25% for pilot; <=10% for full).",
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
    print("   INDIAN ENGLISH AUDIO SAMPLING - SPICOR / INDIEN TTS CORPUS", flush=True)
    print("=" * 65, flush=True)
    print(f"Target Max Clips    : {args.max_clips}", flush=True)
    print(f"Random Seed         : {args.seed}", flush=True)
    print(f"Audio Output Dir    : {args.output_dir}", flush=True)
    print(f"Manifest Path       : {args.manifest}", flush=True)
    print(f"Duration Bounds     : [{args.min_duration}s, {args.max_duration}s]", flush=True)
    print(f"Max Speaker Share   : {args.max_speaker_ratio * 100:.1f}%", flush=True)
    print("=" * 65, flush=True)

    max_per_speaker = max(2, int(args.max_clips * args.max_speaker_ratio))
    print(f"Enforced speaker cap: max {max_per_speaker} clips per speaker.\n", flush=True)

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

    # Check primary gated dataset access or fall back to open IndicTTS-English
    active_dataset = args.fallback_dataset
    use_multi_shard = True
    token = os.environ.get("HF_TOKEN")

    if token:
        try:
            print(f"Testing primary dataset stream '{args.dataset}' with HF_TOKEN...", flush=True)
            ds_test = load_dataset(args.dataset, split=args.split, streaming=True, token=token)
            ds_test = ds_test.cast_column("audio", Audio(decode=False))
            _ = next(iter(ds_test))
            active_dataset = args.dataset
            use_multi_shard = False
            print(f"Successfully authenticated with primary dataset {args.dataset}!\n", flush=True)
        except Exception as e:
            print(f"[NOTICE] SPICOR token access pending ({e}). Using open corpus {active_dataset}.\n", flush=True)
    else:
        print(f"[NOTICE] No HF_TOKEN provided. Using open Indian English corpus '{active_dataset}'.\n", flush=True)

    records = list(existing_records)

    if use_multi_shard:
        shard_indices = list(range(args.total_shards))
        rng = random.Random(args.seed)
        rng.shuffle(shard_indices)

        clips_per_shard = min(max_per_speaker, max(1, int(np.ceil(args.max_clips / len(shard_indices))))) if args.max_clips > 100 else max_per_speaker
        print(f"Starting multi-shard streaming ({len(shard_indices)} shards, target {clips_per_shard} clips/shard)...\n", flush=True)

        for shard_idx in shard_indices:
            if len(records) >= args.max_clips:
                break

            shard_filename = f"data/train-{shard_idx:05d}-of-{args.total_shards:05d}.parquet"
            print(f"--> Connecting to Shard {shard_idx:02d} ({shard_filename})...", flush=True)

            try:
                ds_shard = load_dataset(
                    active_dataset,
                    data_files={"train": shard_filename},
                    split="train",
                    streaming=True,
                )
                ds_shard = ds_shard.cast_column("audio", Audio(decode=False))
            except Exception as e:
                print(f"Warning: Failed to load shard {shard_filename}: {e}", flush=True)
                continue

            shard_clips_taken = 0
            utterance_counter = 0
            for example in ds_shard:
                if len(records) >= args.max_clips or shard_clips_taken >= clips_per_shard:
                    break

                text = str(example.get("text", "")).strip()
                if not text:
                    continue

                utterance_counter += 1
                speaker = f"spk_en_{shard_idx:02d}"
                utterance_id = f"indictts_en_{shard_idx:02d}_{utterance_counter:05d}"

                if utterance_id in seen_utterance_ids:
                    continue

                if speaker_counts.get(speaker, 0) >= max_per_speaker:
                    continue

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

                if duration < args.min_duration or duration > args.max_duration:
                    continue

                filename = f"{speaker}_{utterance_id}.wav"
                rel_path = os.path.join(args.output_dir, filename).replace("\\", "/")

                try:
                    sf.write(rel_path, audio_array, sample_rate)
                except Exception as e:
                    print(f"Error writing audio file {rel_path}: {e}", flush=True)
                    continue

                record = {
                    "file": rel_path,
                    "speaker": speaker,
                    "duration": round(duration, 3),
                    "lang": "en",
                    "text": text,
                }
                records.append(record)
                seen_utterance_ids.add(utterance_id)
                speaker_counts[speaker] = speaker_counts.get(speaker, 0) + 1
                shard_clips_taken += 1

                print(
                    f"[{len(records):>4d}/{args.max_clips}] Saved {filename} "
                    f"({duration:.2f}s, {sample_rate}Hz) | Speaker: {speaker} ({speaker_counts[speaker]}/{max_per_speaker}) | "
                    f"Text: {text[:35]}...",
                    flush=True,
                )

                if len(records) % 10 == 0 or len(records) == args.max_clips:
                    pd.DataFrame(records).to_csv(args.manifest, index=False)

    df_final = pd.DataFrame(records)
    df_final.to_csv(args.manifest, index=False)

    print("\n" + "=" * 65, flush=True)
    print("                 ENGLISH DOWNLOAD COMPLETED", flush=True)
    print("=" * 65, flush=True)
    print(f"Total Clips Saved       : {len(records)}", flush=True)
    if len(records) > 0:
        print(f"Total Duration          : {df_final['duration'].sum():.2f}s ({df_final['duration'].sum()/3600.0:.2f} hours)", flush=True)
        print(f"Total Unique Speakers   : {len(speaker_counts)}", flush=True)
        print(f"Max Speaker Share       : {max(speaker_counts.values()) / len(records) * 100:.1f}%", flush=True)
    print(f"Manifest written to     : {args.manifest}", flush=True)
    print("=" * 65, flush=True)


if __name__ == "__main__":
    main()

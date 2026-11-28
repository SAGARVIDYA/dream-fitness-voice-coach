#!/usr/bin/env python3
"""
scripts/stats.py - Dataset and Manifest Statistics Reporter

Analyzes sample_manifest.csv and prints speaker distribution, duration metrics,
and safety limits (e.g. max speaker share <= 10-15%).
"""

import argparse
import os
import pandas as pd
try:
    from tabulate import tabulate
except ImportError:
    tabulate = None


def analyze_manifest(manifest_path: str):
    if not os.path.exists(manifest_path):
        print(f"Error: Manifest file not found at {manifest_path}")
        return

    df = pd.read_csv(manifest_path)
    required_cols = {"file", "speaker", "duration", "lang", "text"}
    missing_cols = required_cols - set(df.columns)
    if missing_cols:
        print(f"Warning: Manifest missing expected columns: {missing_cols}")

    total_clips = len(df)
    if total_clips == 0:
        print("Manifest is empty.")
        return

    total_duration_sec = df["duration"].sum() if "duration" in df else 0
    total_duration_min = total_duration_sec / 60.0
    total_duration_hr = total_duration_sec / 3600.0

    print("=" * 60)
    print("           DATASET MANIFEST SUMMARY REPORT")
    print("=" * 60)
    print(f"Manifest Path       : {manifest_path}")
    print(f"Total Clips         : {total_clips:,}")
    print(f"Total Audio Duration: {total_duration_sec:.2f}s ({total_duration_min:.2f}m / {total_duration_hr:.3f}h)")

    if "duration" in df:
        print(f"Duration Min / Max  : {df['duration'].min():.2f}s / {df['duration'].max():.2f}s")
        print(f"Duration Mean / Med : {df['duration'].mean():.2f}s / {df['duration'].median():.2f}s")

    if "lang" in df:
        print("\nLanguage Breakdown:")
        for lang, count in df["lang"].value_counts().items():
            print(f"  - {lang}: {count} clips ({count / total_clips * 100:.1f}%)")

    if "speaker" in df:
        speaker_counts = df["speaker"].value_counts()
        num_speakers = len(speaker_counts)
        max_speaker_count = speaker_counts.iloc[0]
        max_speaker_name = speaker_counts.index[0]
        max_speaker_pct = (max_speaker_count / total_clips) * 100.0

        print("\nSpeaker Statistics:")
        print(f"  - Unique Speakers : {num_speakers}")
        print(f"  - Top Speaker     : {max_speaker_name} ({max_speaker_count} clips, {max_speaker_pct:.2f}%)")
        print(f"  - Speaker Limit   : {'PASS (<= 15%)' if max_speaker_pct <= 15.0 or total_clips < 10 else 'FAIL (> 15%)'}")

        print("\nTop 10 Speakers:")
        for spk, cnt in speaker_counts.head(10).items():
            pct = (cnt / total_clips) * 100.0
            print(f"    * {spk:<20}: {cnt:>5} clips ({pct:>5.1f}%)")

    # Audio file existence check
    if "file" in df:
        existing_files = sum(os.path.exists(f) for f in df["file"])
        print(f"\nFile Integrity Check: {existing_files}/{total_clips} files present on disk.")

    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze audio dataset manifest.")
    parser.add_argument(
        "--manifest",
        type=str,
        default="data/raw/tamil/sample_manifest.csv",
        help="Path to manifest CSV file.",
    )
    args = parser.parse_args()
    analyze_manifest(args.manifest)

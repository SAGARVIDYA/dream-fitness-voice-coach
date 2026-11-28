#!/usr/bin/env python3
"""
scripts/encode_dac.py - Pre-encode 44.1 kHz Audio into Descript Audio Codec (DAC) Tokens

Encodes 44.1 kHz mono WAV files into compact (seq_len, 9) torch.int16 tensor files
using ylacombe/dac_44khz (9 codebooks, 44.1 kHz mono).

Outputs:
  - Token files saved to <output_dir>/<rel_path>.pt with shape (seq_len, 9)
  - Enriched manifest with token file path and sequence length
"""

import argparse
import os
import sys
import time
from typing import List, Tuple

import numpy as np
import pandas as pd
import soundfile as sf
import torch
from transformers import DacModel

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)


def load_dac_model(model_id: str = "ylacombe/dac_44khz", device: str = "cuda:0", hf_token: str = None) -> DacModel:
    print(f"Loading DAC Model from '{model_id}' on {device}...")
    model = DacModel.from_pretrained(model_id, token=hf_token)
    model.to(device)
    model.eval()
    print(f"DAC Model loaded: {model.config.sampling_rate} Hz, {model.config.n_codebooks} codebooks.")
    return model


def encode_file(
    model: DacModel,
    audio_path: str,
    device: str = "cuda:0",
) -> Tuple[torch.Tensor, float]:
    """Loads a single audio file and encodes it to (seq_len, 9) tensor."""
    wav, sr = sf.read(audio_path)
    if len(wav.shape) > 1:
        wav = wav.mean(axis=1)

    assert sr == 44100, f"Expected 44.1 kHz, got {sr} for {audio_path}"
    dur = len(wav) / float(sr)

    # Tensor format: (batch_size=1, channels=1, time_steps)
    input_tensor = torch.from_numpy(wav).float().unsqueeze(0).unsqueeze(0).to(device)

    with torch.no_grad():
        encoded = model.encode(input_tensor)
        # audio_codes shape: (1, n_codebooks, seq_len)
        audio_codes = encoded.audio_codes

    # Transpose to (seq_len, n_codebooks) and cast to int16 (values are in [0, 1023])
    # Shape: (seq_len, 9)
    tokens = audio_codes.squeeze(0).transpose(0, 1).cpu().to(torch.int16)
    return tokens, dur


def run_encoding(args):
    print("=" * 75)
    print("      DAC AUDIO TOKEN EXTRACTION (ylacombe/dac_44khz, 9 CODEBOOKS)")
    print("=" * 75)
    print(f"Metadata Manifest : {args.metadata}")
    print(f"Audio Base Dir    : {args.audio_base_dir}")
    print(f"Output Tokens Dir : {args.output_dir}")
    print(f"Device            : {args.device}")
    print(f"Batch Size        : {args.batch_size}")
    if args.max_clips:
        print(f"Max Clips Limit   : {args.max_clips}")
    print("=" * 75)

    assert os.path.exists(args.metadata), f"Metadata not found: {args.metadata}"
    df = pd.read_csv(args.metadata, sep="|")
    if args.max_clips:
        df = df.head(args.max_clips)

    total_clips = len(df)
    print(f"Total clips to encode: {total_clips:,}")

    os.makedirs(args.output_dir, exist_ok=True)

    # Load DAC Model
    model = load_dac_model(
        model_id=args.model_id,
        device=args.device,
        hf_token=args.hf_token,
    )

    t_start = time.time()
    token_records = []
    success_count = 0
    total_audio_sec = 0.0

    for idx, row in df.iterrows():
        audio_rel = row["audio_path"]
        full_audio_path = os.path.join(args.audio_base_dir, audio_rel)

        if not os.path.exists(full_audio_path):
            # Check fallback in case audio_rel already contains 'audio/'
            base_fname = os.path.basename(audio_rel)
            alt_path = os.path.join(args.audio_base_dir, "audio", base_fname)
            if os.path.exists(alt_path):
                full_audio_path = alt_path
            else:
                raise FileNotFoundError(f"Audio file not found: {full_audio_path} (nor at {alt_path})")

        # Destination token file
        base_name = os.path.splitext(os.path.basename(audio_rel))[0]
        token_rel_path = f"{base_name}.pt"
        token_full_path = os.path.join(args.output_dir, token_rel_path)

        # Encode
        tokens, dur = encode_file(model, full_audio_path, device=args.device)
        seq_len, num_codebooks = tokens.shape
        assert num_codebooks == 9, f"Expected 9 codebooks, got {num_codebooks}"
        assert seq_len > 0, f"Empty sequence length for {audio_rel}"

        # Save compact tensor
        torch.save(tokens, token_full_path)

        success_count += 1
        total_audio_sec += dur

        token_records.append({
            "audio_path": audio_rel,
            "token_path": f"dac_tokens/{token_rel_path}",
            "seq_len": seq_len,
            "duration": round(dur, 2),
        })

        if success_count % 100 == 0 or success_count == total_clips:
            elapsed = time.time() - t_start
            rtf = elapsed / total_audio_sec if total_audio_sec > 0 else 0
            rate = success_count / elapsed if elapsed > 0 else 0
            print(
                f"[{success_count:>5d}/{total_clips}] "
                f"Rate: {rate:5.1f} clips/s | RTF: {rtf:5.3f}x | "
                f"Audio: {total_audio_sec/60:.1f}m encoded in {elapsed/60:.1f}m"
            )

    elapsed_total = time.time() - t_start
    overall_rtf = elapsed_total / total_audio_sec if total_audio_sec > 0 else 0

    print("\n" + "=" * 75)
    print("               DAC ENCODING SUMMARY")
    print("=" * 75)
    print(f"Total Clips Encoded  : {success_count:,} / {total_clips:,}")
    print(f"Total Audio Duration : {total_audio_sec/3600.0:.2f} hours")
    print(f"Total Wall Time      : {elapsed_total:.1f}s ({elapsed_total/60.0:.2f} minutes)")
    print(f"Average Encoding RTF : {overall_rtf:.4f}x ({1.0/overall_rtf:.1f}x faster than real-time)")
    print(f"Output Directory     : {args.output_dir}")
    print("=" * 75)

    # Save token manifest
    df_tokens = pd.DataFrame(token_records)
    manifest_out = os.path.join(os.path.dirname(args.output_dir), "token_manifest.csv")
    df_tokens.to_csv(manifest_out, index=False)
    print(f"Saved token manifest to: {manifest_out}")


def main():
    parser = argparse.ArgumentParser(description="Encode audio files into DAC tokens")
    parser.add_argument("--metadata", type=str, default="data/processed/metadata_descriptions.csv", help="Path to metadata manifest")
    parser.add_argument("--audio_base_dir", type=str, default="data/processed", help="Base directory where audio files live")
    parser.add_argument("--output_dir", type=str, default="data/processed/dac_tokens", help="Directory to save token .pt files")
    parser.add_argument("--model_id", type=str, default="ylacombe/dac_44khz", help="Hugging Face DAC model id")
    parser.add_argument("--hf_token", type=str, default=None, help="Hugging Face access token")
    parser.add_argument("--device", type=str, default="cuda:0" if torch.cuda.is_available() else "cpu", help="Compute device")
    parser.add_argument("--batch_size", type=int, default=1, help="Encoding batch size")
    parser.add_argument("--max_clips", type=int, default=None, help="Optional max clips for testing")
    args = parser.parse_args()

    run_encoding(args)


if __name__ == "__main__":
    main()

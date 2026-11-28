#!/usr/bin/env python3
"""
scripts/preprocess.py - End-to-End Audio Preprocessing, Quality Filtering, and Speaker-Disjoint Split Pipeline

Implements Phase 2 requirements for ai4bharat/indic-parler-tts:
  1. Exact Resampling to 44.1 kHz (ylacombe/dac_44khz DAC codec) via polyphase filtering.
  2. Voice Activity Detection (VAD) silence trimming with 0.2s clean edges & [2.0s, 15.0s] bounds.
  3. Quality and SNR filter (SNR >= 15.0 dB) executed before Whisper.
  4. Broadcast Loudness Normalization to -23.0 LUFS with 0.95 peak limiter.
  5. Text cleanup: Unicode NFC normalization, number/symbol expansion, Tamil code-mix filtering (<= 25% Latin).
  6. Whisper ASR verification with language-calibrated thresholds:
       - Indian English (SPICOR / IndicTTS-EN): CER <= 15.0%
       - Conversational Tamil (SPRING-INX): CER <= 45.0%
  7. Quality-based ranking (lowest CER + highest SNR):
       - Retains top cleanest ~3,650 Tamil + ~2,250 English clips (~5,900 clips total).
  8. Strict Speaker-Disjoint Partition (zero speaker overlap between train, val, test):
       - train: ~3,400 Tamil + ~2,100 English (~5,500 clips)
       - val:   ~150 Tamil   + ~100 English   (~250 clips)
       - test:  ~100 Tamil   + ~50 English    (~150 clips)
  9. Generates data/processed/metadata.csv (audio_path|text|lang|speaker|split).
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import math
import os
import random
import re
import sys
import time
import unicodedata
from typing import Dict, List, Optional, Tuple

import jiwer
import numpy as np
import pandas as pd
import pyloudnorm as pyln
from scipy import signal
import soundfile as sf
from faster_whisper import WhisperModel

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)


# ==============================================================================
# NUMBER AND SYMBOL EXPANSION TABLES
# ==============================================================================

EN_NUM_WORDS = {
    0: "zero", 1: "one", 2: "two", 3: "three", 4: "four",
    5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
    10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen",
    15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen", 19: "nineteen",
    20: "twenty", 30: "thirty", 40: "forty", 50: "fifty",
    60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety",
}

TA_NUM_WORDS = {
    0: "பூஜ்ஜியம்", 1: "ஒன்று", 2: "இரண்டு", 3: "மூன்று", 4: "நான்கு",
    5: "ஐந்து", 6: "ஆறு", 7: "ஏழு", 8: "எட்டு", 9: "ஒன்பது",
    10: "பத்து", 11: "பதினொன்று", 12: "பன்னிரண்டு", 13: "பதின்மூன்று", 14: "பதினான்கு",
    15: "பதினைந்து", 16: "பதினாறு", 17: "பதினேழு", 18: "பதினெட்டு", 19: "பத்தொன்பது",
    20: "இருபது", 30: "முப்பது", 40: "நாற்பது", 50: "ஐம்பது",
    60: "அறுபது", 70: "எழுபது", 80: "எண்பது", 90: "தொண்ணூறு", 100: "நூறு",
}

TA_TENS_PREFIX = {
    20: "இருபத்து", 30: "முப்பத்து", 40: "நாற்பத்து",
    50: "ஐம்பத்து", 60: "அறுபத்து", 70: "எழுபத்து",
    80: "எண்பத்து", 90: "தொண்ணூற்று",
}


def expand_number_en(num_str: str) -> str:
    """Expands English numeric strings into written words."""
    try:
        val = int(num_str)
        if val in EN_NUM_WORDS:
            return EN_NUM_WORDS[val]
        if val < 100:
            tens = (val // 10) * 10
            rem = val % 10
            return f"{EN_NUM_WORDS[tens]} {EN_NUM_WORDS[rem]}"
        if val < 1000:
            hundreds = val // 100
            rem = val % 100
            rem_str = f" and {expand_number_en(str(rem))}" if rem else ""
            return f"{EN_NUM_WORDS[hundreds]} hundred{rem_str}"
        return " ".join(EN_NUM_WORDS.get(int(d), d) for d in num_str)
    except Exception:
        return num_str


def expand_number_ta(num_str: str) -> str:
    """Expands Tamil numeric strings into written Tamil words."""
    try:
        val = int(num_str)
        if val in TA_NUM_WORDS:
            return TA_NUM_WORDS[val]
        if val < 100:
            tens = (val // 10) * 10
            rem = val % 10
            prefix = TA_TENS_PREFIX.get(tens, TA_NUM_WORDS.get(tens, ""))
            return f"{prefix} {TA_NUM_WORDS[rem]}"
        return " ".join(TA_NUM_WORDS.get(int(d), d) for d in num_str)
    except Exception:
        return num_str


# ==============================================================================
# TEXT NORMALIZATION AND QUALITY UTILITIES
# ==============================================================================

def clean_text(text: str, lang: str = "en") -> str:
    """Applies Unicode NFC normalization, numeral expansion, and symbol cleanup."""
    if not isinstance(text, str):
        return ""

    # Unicode NFC normalization
    text = unicodedata.normalize("NFC", text)

    # Symbol expansions
    symbol_map = {
        "%": " percent " if lang == "en" else " சதவீதம் ",
        "&": " and " if lang == "en" else " மற்றும் ",
        "+": " plus " if lang == "en" else " கூட்டல் ",
        "$": " dollars " if lang == "en" else " டாலர் ",
        "₹": " rupees " if lang == "en" else " ரூபாய் ",
    }
    for sym, rep in symbol_map.items():
        text = text.replace(sym, rep)

    # Number expansions
    if lang == "en":
        text = re.sub(r"\b\d+\b", lambda m: expand_number_en(m.group(0)), text)
    elif lang == "ta":
        text = re.sub(r"\b\d+\b", lambda m: expand_number_ta(m.group(0)), text)

    # Clean whitespace and unwanted characters
    text = re.sub(r"[\t\r\n]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def is_heavily_code_mixed(text: str, lang: str = "ta", max_latin_ratio: float = 0.25) -> bool:
    """Identifies heavily code-mixed text based on Latin character ratio."""
    if lang != "ta":
        return False

    alpha_chars = [c for c in text if c.isalpha()]
    if not alpha_chars:
        return False

    latin_chars = [c for c in alpha_chars if "a" <= c.lower() <= "z"]
    ratio = len(latin_chars) / float(len(alpha_chars))
    return ratio > max_latin_ratio


def normalize_for_cer(text: str, lang: str = "en") -> str:
    """Normalizes text for CER computation."""
    text = unicodedata.normalize("NFC", text).lower()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ==============================================================================
# AUDIO PROCESSING & VAD UTILITIES
# ==============================================================================

def vad_trim_audio(
    audio: np.ndarray,
    sr: int,
    frame_ms: float = 30.0,
    hop_ms: float = 10.0,
    pad_sec: float = 0.2,
    db_dynamic_thresh: float = 30.0,
) -> Tuple[np.ndarray, float, float, float]:
    """Energy-based Voice Activity Detection (VAD) trimming with 0.2s padding and SNR estimation."""
    frame_len = int(sr * (frame_ms / 1000.0))
    hop_len = int(sr * (hop_ms / 1000.0))

    if len(audio) < frame_len:
        return audio, 0.0, len(audio) / sr, 0.0

    num_frames = 1 + (len(audio) - frame_len) // hop_len
    energies = np.zeros(num_frames, dtype=np.float32)

    for i in range(num_frames):
        start = i * hop_len
        frame = audio[start : start + frame_len]
        energies[i] = np.sqrt(np.mean(frame**2) + 1e-12)

    max_energy = np.max(energies)
    if max_energy <= 1e-6:
        return audio, 0.0, len(audio) / sr, -10.0

    energy_thresh = max(max_energy * (10 ** (-db_dynamic_thresh / 20.0)), 1e-4)
    speech_frames = np.where(energies >= energy_thresh)[0]
    if len(speech_frames) == 0:
        return audio, 0.0, len(audio) / sr, 0.0

    start_frame = max(0, speech_frames[0])
    end_frame = min(num_frames - 1, speech_frames[-1])

    pad_frames = int((pad_sec * 1000.0) / hop_ms)
    start_sample = max(0, (start_frame - pad_frames) * hop_len)
    end_sample = min(len(audio), (end_frame + pad_frames) * hop_len + frame_len)

    trimmed = audio[start_sample:end_sample]

    speech_energy = np.mean(energies[speech_frames] ** 2)
    noise_frames = np.where(energies < energy_thresh)[0]
    if len(noise_frames) > 0:
        noise_energy = np.mean(energies[noise_frames] ** 2)
    else:
        noise_energy = np.percentile(energies**2, 10) + 1e-12

    snr_db = 10.0 * np.log10((speech_energy + 1e-12) / (noise_energy + 1e-12))
    trim_start = start_sample / sr
    trim_end = end_sample / sr

    return trimmed, trim_start, trim_end, snr_db


def resample_audio(audio: np.ndarray, orig_sr: int, target_sr: int = 44100) -> np.ndarray:
    """Polyphase high-fidelity resampling to exact target sample rate."""
    if orig_sr == target_sr:
        return audio.astype(np.float32)

    common_gcd = math.gcd(orig_sr, target_sr)
    up = target_sr // common_gcd
    down = orig_sr // common_gcd
    resampled = signal.resample_poly(audio, up, down).astype(np.float32)
    return resampled


def normalize_loudness(
    audio: np.ndarray,
    sr: int = 44100,
    target_lufs: float = -23.0,
    peak_limit: float = 0.95,
) -> np.ndarray:
    """Normalizes integrated loudness to target LUFS with broadcast peak limiter."""
    try:
        meter = pyln.Meter(sr)
        loudness = meter.integrated_loudness(audio)
        if not np.isneginf(loudness) and not np.isnan(loudness):
            audio_norm = pyln.normalize.loudness(audio, loudness, target_lufs)
        else:
            rms = np.sqrt(np.mean(audio**2) + 1e-9)
            target_rms = 10 ** (-20.0 / 20.0)
            audio_norm = audio * (target_rms / rms)
    except Exception:
        rms = np.sqrt(np.mean(audio**2) + 1e-9)
        target_rms = 10 ** (-20.0 / 20.0)
        audio_norm = audio * (target_rms / rms)

    peak = np.max(np.abs(audio_norm))
    if peak > peak_limit:
        audio_norm = audio_norm * (peak_limit / peak)

    return audio_norm.astype(np.float32)


# ==============================================================================
# PIPELINE STAGES (FAST PRE-FILTER + MULTI-WORKER WHISPER ASR)
# ==============================================================================

def fast_prefilter(
    cand: dict,
    min_dur: float = 2.0,
    max_dur: float = 15.0,
    min_snr: float = 15.0,
    max_code_mixing: float = 0.25,
) -> Tuple[bool, str, dict, Optional[np.ndarray], int]:
    """
    Executes fast checks (<5ms) before invoking Whisper:
    1. Text cleanup & code mixing check.
    2. Audio loading, VAD trimming (0.2s padding), duration bounds check.
    3. SNR quality estimation (SNR >= 15.0 dB).
    """
    file_path = cand["file"]
    lang = str(cand["lang"])
    raw_text = str(cand["text"])

    if not os.path.exists(file_path):
        return False, "FILE_NOT_FOUND", {}, None, 0

    cleaned_text = clean_text(raw_text, lang=lang)
    if len(cleaned_text.strip()) == 0:
        return False, "EMPTY_TEXT", {}, None, 0

    if is_heavily_code_mixed(cleaned_text, lang=lang, max_latin_ratio=max_code_mixing):
        return False, "REJECT_CODE_MIXING", {"orig_text": raw_text, "cleaned_text": cleaned_text}, None, 0

    try:
        audio_raw, orig_sr = sf.read(file_path, dtype="float32")
    except Exception as e:
        return False, f"AUDIO_READ_ERROR: {e}", {}, None, 0

    orig_dur = len(audio_raw) / float(orig_sr)

    trimmed_audio, trim_start, trim_end, snr_db = vad_trim_audio(
        audio_raw, orig_sr, pad_sec=0.2, db_dynamic_thresh=30.0
    )
    trimmed_dur = len(trimmed_audio) / float(orig_sr)

    if trimmed_dur < min_dur or trimmed_dur > max_dur:
        return False, "REJECT_DURATION_POST_VAD", {
            "orig_dur": round(orig_dur, 2),
            "trimmed_dur": round(trimmed_dur, 2),
            "orig_text": raw_text,
            "cleaned_text": cleaned_text,
        }, None, 0

    if snr_db < min_snr:
        return False, "REJECT_LOW_SNR", {
            "orig_dur": round(orig_dur, 2),
            "trimmed_dur": round(trimmed_dur, 2),
            "snr_db": round(snr_db, 1),
            "orig_text": raw_text,
            "cleaned_text": cleaned_text,
        }, None, 0

    base_metrics = {
        "speaker": str(cand["speaker"]),
        "lang": lang,
        "orig_file": file_path,
        "orig_dur": round(orig_dur, 2),
        "orig_sr": orig_sr,
        "trimmed_dur": round(trimmed_dur, 2),
        "snr_db": round(snr_db, 1),
        "orig_text": raw_text,
        "cleaned_text": cleaned_text,
    }

    return True, "PREFILTER_PASSED", base_metrics, trimmed_audio, orig_sr


def verify_whisper_and_normalize(
    cand_tuple: Tuple[dict, dict, np.ndarray, int],
    whisper_model: WhisperModel,
    target_sr: int = 44100,
    target_lufs: float = -23.0,
    en_max_cer: float = 0.15,
    ta_max_cer: float = 0.45,
) -> Tuple[bool, str, dict, Optional[np.ndarray]]:
    """
    Runs Whisper ASR on 16kHz audio, verifies CER against ground truth,
    and resamples + normalizes loudness if passed.
    """
    cand, base_metrics, trimmed_audio, orig_sr = cand_tuple
    lang = base_metrics["lang"]
    cleaned_text = base_metrics["cleaned_text"]
    max_cer = ta_max_cer if lang == "ta" else en_max_cer

    # Downsample to 16 kHz for Whisper
    if orig_sr != 16000:
        gcd = math.gcd(orig_sr, 16000)
        whisper_audio = signal.resample_poly(trimmed_audio, 16000 // gcd, orig_sr // gcd).astype(np.float32)
    else:
        whisper_audio = trimmed_audio.astype(np.float32)

    try:
        segments, _ = whisper_model.transcribe(
            whisper_audio,
            language=lang,
            beam_size=1,
            temperature=0.0,
            vad_filter=False,
            without_timestamps=True,
            condition_on_previous_text=False,
        )
        hyp_text = " ".join(s.text for s in segments).strip()
    except Exception as e:
        return False, f"WHISPER_ERROR: {e}", base_metrics, None

    ref_norm = normalize_for_cer(cleaned_text, lang=lang)
    hyp_norm = normalize_for_cer(hyp_text, lang=lang)
    cer = jiwer.cer(ref_norm, hyp_norm) if ref_norm else 1.0

    metrics = dict(base_metrics)
    metrics["cer"] = round(cer, 3)
    metrics["whisper_hyp"] = hyp_text

    if cer > max_cer:
        return False, "REJECT_WHISPER_CER", metrics, None

    # Resample to exact 44.1 kHz codec sample rate
    audio_44k = resample_audio(trimmed_audio, orig_sr, target_sr)

    # Broadcast Loudness Normalization (-23 LUFS)
    audio_final = normalize_loudness(audio_44k, sr=target_sr, target_lufs=target_lufs)
    final_dur = len(audio_final) / float(target_sr)

    metrics["trimmed_dur"] = round(final_dur, 2)
    metrics["final_sr"] = target_sr

    return True, "PASSED", metrics, audio_final


# ==============================================================================
# SPEAKER-DISJOINT PARTITIONING UTILITY
# ==============================================================================

def create_speaker_disjoint_splits(
    df: pd.DataFrame,
    lang: str,
    target_train: int,
    target_val: int,
    target_test: int,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Partitions dataframe by speaker with ZERO speaker overlap across train, val, test.
    Selects speakers whose clip counts best align with val and test targets.
    """
    df_lang = df[df["lang"] == lang].copy()
    speaker_counts = df_lang["speaker"].value_counts().to_dict()
    speakers = list(speaker_counts.keys())

    # Deterministic shuffle with seed
    rng = random.Random(seed + (1 if lang == "en" else 2))
    rng.shuffle(speakers)

    # Sort available speakers by how close their clip count is to target_test
    best_test_spk = min(speakers, key=lambda s: abs(speaker_counts[s] - target_test))
    test_speakers = {best_test_spk}
    remaining_after_test = [s for s in speakers if s not in test_speakers]

    # Best speaker for val among remaining
    best_val_spk = min(remaining_after_test, key=lambda s: abs(speaker_counts[s] - target_val))
    val_speakers = {best_val_spk}
    train_speakers = set([s for s in remaining_after_test if s not in val_speakers])

    # Assert zero overlap
    assert len(train_speakers & val_speakers) == 0, f"Speaker overlap between train and val in {lang}!"
    assert len(train_speakers & test_speakers) == 0, f"Speaker overlap between train and test in {lang}!"
    assert len(val_speakers & test_speakers) == 0, f"Speaker overlap between val and test in {lang}!"

    def assign_split(spk):
        if spk in test_speakers:
            return "test"
        elif spk in val_speakers:
            return "val"
        else:
            return "train"

    df_lang["split"] = df_lang["speaker"].apply(assign_split)
    return df_lang


# ==============================================================================
# MAIN PIPELINE RUNNER
# ==============================================================================

def run_pipeline(args):
    random.seed(args.seed)
    np.random.seed(args.seed)

    print("=" * 70, flush=True)
    print("   TTS AUDIO PREPROCESSING, QUALITY FILTERING & SPEAKER SPLITS", flush=True)
    print("=" * 70, flush=True)
    print(f"Target Codec Sample Rate : {args.target_sr} Hz (44.1 kHz DAC)")
    print(f"Duration Bounds          : [{args.min_duration}s, {args.max_duration}s] (VAD 0.2s padding)")
    print(f"Quality SNR Threshold    : SNR >= {args.min_snr} dB")
    print(f"Loudness Target          : {args.target_lufs} LUFS (Broadcast Normalization)")
    print(f"ASR Calibrated CER       : English <= {args.en_max_cer*100:.1f}%, Tamil <= {args.ta_max_cer*100:.1f}%")
    print(f"Quality Ranking Targets  : Tamil ~{args.target_ta_clips:,} clips, English ~{args.target_en_clips:,} clips")
    print(f"Output Audio Directory   : {os.path.join(args.output_dir, 'audio')}")
    print(f"Parallel Workers         : {args.num_workers} workers ({args.cpu_threads_per_worker} threads/worker)")
    print("=" * 70, flush=True)

    df_ta = pd.read_csv(args.tamil_manifest) if os.path.exists(args.tamil_manifest) else pd.DataFrame()
    df_en = pd.read_csv(args.english_manifest) if os.path.exists(args.english_manifest) else pd.DataFrame()

    print(f"Loaded Raw Tamil Manifest   : {len(df_ta):,} clips ({df_ta['speaker'].nunique() if not df_ta.empty else 0} speakers)")
    print(f"Loaded Raw English Manifest : {len(df_en):,} clips ({df_en['speaker'].nunique() if not df_en.empty else 0} speakers)")

    out_audio_dir = os.path.join(args.output_dir, "audio")
    os.makedirs(out_audio_dir, exist_ok=True)

    final_metadata_path = os.path.join(args.output_dir, "metadata.csv")
    audit_path = os.path.join(args.output_dir, "audit_log.csv")

    # Load existing audit records from previous runs and pilot
    existing_audits = {}
    for prev_path in [audit_path, "data/processed/pilot/manifest_audit_log.csv"]:
        if os.path.exists(prev_path):
            try:
                df_prev = pd.read_csv(prev_path)
                for _, r in df_prev.iterrows():
                    f = r["orig_file"]
                    if f not in existing_audits:
                        existing_audits[f] = r.to_dict()
                print(f"Loaded audit log from {prev_path}: {len(existing_audits):,} clips recorded.")
            except Exception as e:
                print(f"Notice loading {prev_path}: {e}")

    # Build balanced round-robin candidate list across speakers
    rng = random.Random(args.seed)
    cands_by_speaker = {}
    
    for r in df_en.to_dict("records"):
        spk = f"en_{r['speaker']}"
        cands_by_speaker.setdefault(spk, []).append(r)
    for r in df_ta.to_dict("records"):
        spk = f"ta_{r['speaker']}"
        cands_by_speaker.setdefault(spk, []).append(r)

    for spk in cands_by_speaker:
        rng.shuffle(cands_by_speaker[spk])

    # Interleave speakers
    all_candidates = []
    max_spk_len = max(len(v) for v in cands_by_speaker.values()) if cands_by_speaker else 0
    spk_keys = list(cands_by_speaker.keys())
    rng.shuffle(spk_keys)

    for i in range(max_spk_len):
        for spk in spk_keys:
            if i < len(cands_by_speaker[spk]):
                all_candidates.append(cands_by_speaker[spk][i])

    print(f"Total balanced candidate stream: {len(all_candidates):,} clips across {len(spk_keys)} speakers\n", flush=True)

    print(f"Initializing WhisperModel('{args.whisper_model}', compute_type='{args.whisper_compute}', num_workers={args.num_workers}, cpu_threads={args.cpu_threads_per_worker})...", flush=True)
    whisper_model = WhisperModel(
        args.whisper_model,
        device=args.whisper_device,
        compute_type=args.whisper_compute,
        local_files_only=True,
        num_workers=args.num_workers,
        cpu_threads=args.cpu_threads_per_worker,
    )
    print("Whisper model loaded successfully!\n", flush=True)

    rejection_counts = {
        "REJECT_CODE_MIXING": 0,
        "REJECT_DURATION_POST_VAD": 0,
        "REJECT_LOW_SNR": 0,
        "REJECT_WHISPER_CER": 0,
        "OTHER_ERROR": 0,
        "PASSED": 0,
    }

    results_log = []
    passing_clips = []
    seen_files = set()
    t_start = time.time()

    # Pre-populate passing clips from existing audits if audio file exists
    for f, prev in existing_audits.items():
        seen_files.add(f)
        status = prev.get("status", "REJECT")
        reason = prev.get("reason", "OTHER_ERROR")
        if reason in rejection_counts:
            rejection_counts[reason] += 1
        else:
            rejection_counts["OTHER_ERROR"] += 1
        results_log.append(prev)

        if status == "KEEP":
            base_name = os.path.splitext(os.path.basename(f))[0]
            out_filename = f"{base_name}_44k.wav"
            out_rel_path = os.path.join(out_audio_dir, out_filename).replace("\\", "/")
            if os.path.exists(out_rel_path):
                prev["proc_audio_path"] = f"audio/{out_filename}"
                passing_clips.append(prev)

    print(f"Pre-loaded from audit logs: {len(results_log):,} evaluations ({len(passing_clips):,} confirmed clean clips).", flush=True)

    # Process in batches using ThreadPoolExecutor for concurrent Whisper transcription
    batch_size = args.batch_size
    cand_stream = [c for c in all_candidates if c["file"] not in seen_files]

    print(f"Candidates remaining for evaluation: {len(cand_stream):,} clips\n", flush=True)

    with ThreadPoolExecutor(max_workers=args.num_workers) as executor:
        for b_idx in range(0, len(cand_stream), batch_size):
            batch = cand_stream[b_idx : b_idx + batch_size]
            to_whisper = []

            ta_passed_current = sum(1 for c in passing_clips if c.get("lang") == "ta")
            en_passed_current = sum(1 for c in passing_clips if c.get("lang") == "en")

            for cand in batch:
                file_path = cand["file"]
                seen_files.add(file_path)

                # If a language's quota has already reached target with safety margin, skip further evaluation
                if cand["lang"] == "en" and en_passed_current >= args.target_en_clips + 50:
                    continue
                if cand["lang"] == "ta" and ta_passed_current >= args.target_ta_clips + 50:
                    continue

                passed, reason, metrics, trimmed_audio, orig_sr = fast_prefilter(
                    cand,
                    min_dur=args.min_duration,
                    max_dur=args.max_duration,
                    min_snr=args.min_snr,
                    max_code_mixing=args.max_code_mixing,
                )

                if not passed:
                    if reason in rejection_counts:
                        rejection_counts[reason] += 1
                    else:
                        rejection_counts["OTHER_ERROR"] += 1

                    cand_info = {
                        "idx": len(results_log) + 1,
                        "orig_file": file_path,
                        "speaker": cand["speaker"],
                        "lang": cand["lang"],
                        "status": "REJECT",
                        "reason": reason,
                        **metrics,
                    }
                    results_log.append(cand_info)
                else:
                    to_whisper.append((cand, metrics, trimmed_audio, orig_sr))

            # Run parallel Whisper ASR on pre-filtered clips
            if to_whisper:
                whisper_fn = lambda item: verify_whisper_and_normalize(
                    item,
                    whisper_model=whisper_model,
                    target_sr=args.target_sr,
                    target_lufs=args.target_lufs,
                    en_max_cer=args.en_max_cer,
                    ta_max_cer=args.ta_max_cer,
                )
                whisper_results = list(executor.map(whisper_fn, to_whisper))

                for (cand, base_metrics, trimmed_audio, orig_sr), (passed_w, reason_w, metrics_w, audio_final) in zip(to_whisper, whisper_results):
                    if reason_w in rejection_counts:
                        rejection_counts[reason_w] += 1
                    else:
                        rejection_counts["OTHER_ERROR"] += 1

                    cand_info = {
                        "idx": len(results_log) + 1,
                        "orig_file": cand["file"],
                        "speaker": cand["speaker"],
                        "lang": cand["lang"],
                        "status": "KEEP" if passed_w else "REJECT",
                        "reason": reason_w,
                        **metrics_w,
                    }
                    results_log.append(cand_info)

                    if passed_w and audio_final is not None:
                        base_name = os.path.splitext(os.path.basename(cand["file"]))[0]
                        out_filename = f"{base_name}_44k.wav"
                        out_rel_path = os.path.join(out_audio_dir, out_filename).replace("\\", "/")

                        sf.write(out_rel_path, audio_final, args.target_sr)

                        cand_info["proc_audio_path"] = f"audio/{out_filename}"
                        passing_clips.append(cand_info)

            # Progress check & periodic audit flush
            processed_so_far = len(results_log)
            if (b_idx // batch_size) % 5 == 0 or (b_idx + batch_size) >= len(cand_stream):
                pd.DataFrame(results_log).to_csv(audit_path, index=False)
                elapsed = time.time() - t_start
                rate = processed_so_far / elapsed if elapsed > 0 else 0
                ta_passed = sum(1 for c in passing_clips if c.get("lang") == "ta")
                en_passed = sum(1 for c in passing_clips if c.get("lang") == "en")

                print(
                    f"[{processed_so_far:>5d}/{len(all_candidates)}] ({rate:.2f} clips/s) | "
                    f"Passed: {len(passing_clips)} (TA: {ta_passed}/{args.target_ta_clips}, EN: {en_passed}/{args.target_en_clips}) | "
                    f"Rej: CodeMix {rejection_counts['REJECT_CODE_MIXING']}, "
                    f"Dur {rejection_counts['REJECT_DURATION_POST_VAD']}, "
                    f"SNR {rejection_counts['REJECT_LOW_SNR']}, "
                    f"CER {rejection_counts['REJECT_WHISPER_CER']}",
                    flush=True,
                )

                if ta_passed >= args.target_ta_clips and en_passed >= args.target_en_clips:
                    print(f"\nTarget quotas achieved with safe margins (Tamil: {ta_passed}/{args.target_ta_clips}, English: {en_passed}/{args.target_en_clips}). Concluding evaluation.", flush=True)
                    break

    # Final audit log flush
    pd.DataFrame(results_log).to_csv(audit_path, index=False)
    print(f"\nAudit log saved to: {audit_path}")

    # ==============================================================================
    # QUALITY RANKING & TOP SUBSET SELECTION
    # ==============================================================================
    df_pass = pd.DataFrame(passing_clips)
    print("\n" + "=" * 70)
    print("           QUALITY RANKING & SELECTION")
    print("=" * 70)

    # Rank Tamil clips (lowest CER, then highest SNR)
    df_pass_ta = df_pass[df_pass["lang"] == "ta"].copy()
    df_pass_ta = df_pass_ta.sort_values(by=["cer", "snr_db"], ascending=[True, False])
    selected_ta = df_pass_ta.head(args.target_ta_clips).copy()
    print(f"Tamil Passing Clips   : {len(df_pass_ta):,} -> Selected Top Clean: {len(selected_ta):,}")

    # Rank English clips (lowest CER, then highest SNR)
    df_pass_en = df_pass[df_pass["lang"] == "en"].copy()
    df_pass_en = df_pass_en.sort_values(by=["cer", "snr_db"], ascending=[True, False])
    selected_en = df_pass_en.head(args.target_en_clips).copy()
    print(f"English Passing Clips : {len(df_pass_en):,} -> Selected Top Clean: {len(selected_en):,}")

    # ==============================================================================
    # SPEAKER-DISJOINT PARTITION (TRAIN / VAL / TEST)
    # ==============================================================================
    print("\n" + "=" * 70)
    print("        SPEAKER-DISJOINT PARTITION (ZERO OVERLAP)")
    print("=" * 70)

    # Partition Tamil (~3,400 train, ~150 val, ~100 test)
    split_ta = create_speaker_disjoint_splits(
        selected_ta,
        lang="ta",
        target_train=3400,
        target_val=150,
        target_test=100,
        seed=args.seed,
    )

    # Partition English (~2,100 train, ~100 val, ~50 test)
    split_en = create_speaker_disjoint_splits(
        selected_en,
        lang="en",
        target_train=2100,
        target_val=100,
        target_test=50,
        seed=args.seed,
    )

    df_final = pd.concat([split_ta, split_en], ignore_index=True)

    # Prepare metadata.csv format: audio_path|text|lang|speaker|split
    df_metadata = pd.DataFrame({
        "audio_path": df_final["proc_audio_path"],
        "text": df_final["cleaned_text"],
        "lang": df_final["lang"],
        "speaker": df_final["speaker"],
        "split": df_final["split"],
        "duration": df_final["trimmed_dur"],
        "cer": df_final["cer"],
        "snr_db": df_final["snr_db"],
    })

    # Save metadata.csv with pipe delimiter
    df_metadata[["audio_path", "text", "lang", "speaker", "split"]].to_csv(
        final_metadata_path, sep="|", index=False
    )
    print(f"Final Metadata Written : {final_metadata_path}")

    # Also save extended metrics csv
    ext_metadata_path = final_metadata_path.replace(".csv", "_extended.csv")
    df_metadata.to_csv(ext_metadata_path, index=False)

    # Clean up any unselected audio in output directory
    selected_audio_files = set(os.path.basename(p) for p in df_metadata["audio_path"])
    existing_wavs = os.listdir(out_audio_dir)
    pruned_count = 0
    for w in existing_wavs:
        if w.endswith(".wav") and w not in selected_audio_files:
            try:
                os.remove(os.path.join(out_audio_dir, w))
                pruned_count += 1
            except Exception:
                pass
    if pruned_count > 0:
        print(f"Pruned unselected audio files: {pruned_count} files removed from {out_audio_dir}")

    # ==============================================================================
    # SUMMARY REPORT GENERATION
    # ==============================================================================
    print("\n" + "=" * 75)
    print("               PHASE 2 SUMMARY REPORT")
    print("=" * 75)

    summary_rows = []
    for split_name in ["train", "val", "test", "total"]:
        if split_name == "total":
            sub = df_metadata
        else:
            sub = df_metadata[df_metadata["split"] == split_name]

        sub_ta = sub[sub["lang"] == "ta"]
        sub_en = sub[sub["lang"] == "en"]

        summary_rows.append({
            "Split": split_name.upper(),
            "Tamil Clips": len(sub_ta),
            "Tamil Spks": sub_ta["speaker"].nunique(),
            "Tamil Hours": round(sub_ta["duration"].sum() / 3600.0, 2),
            "Tamil Mean CER": f"{sub_ta['cer'].mean()*100:.1f}%" if len(sub_ta) > 0 else "0.0%",
            "English Clips": len(sub_en),
            "English Spks": sub_en["speaker"].nunique(),
            "English Hours": round(sub_en["duration"].sum() / 3600.0, 2),
            "English Mean CER": f"{sub_en['cer'].mean()*100:.1f}%" if len(sub_en) > 0 else "0.0%",
            "Total Clips": len(sub),
            "Total Hours": round(sub["duration"].sum() / 3600.0, 2),
        })

    df_summary = pd.DataFrame(summary_rows)
    print(df_summary.to_string(index=False))

    # Verify speaker disjointness assertion
    for lang in ["ta", "en"]:
        sub_lang = df_metadata[df_metadata["lang"] == lang]
        spk_train = set(sub_lang[sub_lang["split"] == "train"]["speaker"])
        spk_val = set(sub_lang[sub_lang["split"] == "val"]["speaker"])
        spk_test = set(sub_lang[sub_lang["split"] == "test"]["speaker"])

        overlap_tv = spk_train & spk_val
        overlap_tt = spk_train & spk_test
        overlap_vt = spk_val & spk_test

        print(f"\nSpeaker Leakage Verification ({lang.upper()}):")
        print(f"  Train Spks: {len(spk_train)} | Val Spks: {len(spk_val)} | Test Spks: {len(spk_test)}")
        print(f"  Train & Val Overlap  : {len(overlap_tv)} (Expected 0)")
        print(f"  Train & Test Overlap : {len(overlap_tt)} (Expected 0)")
        print(f"  Val & Test Overlap   : {len(overlap_vt)} (Expected 0)")
        assert len(overlap_tv) == 0 and len(overlap_tt) == 0 and len(overlap_vt) == 0, f"CRITICAL: Speaker leakage detected in {lang}!"

    # Calculate audio directory size
    total_audio_bytes = sum(os.path.getsize(os.path.join(out_audio_dir, f)) for f in os.listdir(out_audio_dir) if f.endswith(".wav"))
    print(f"\nProcessed Audio Folder Size : {total_audio_bytes / (1024**3):.2f} GB ({len(selected_audio_files):,} WAV files)")
    print("=" * 75)
    print(" ALL PHASE 2B GATES & SPEAKER-DISJOINT ASSERTIONS PASSED!")
    print("=" * 75 + "\n")


def parse_args():
    parser = argparse.ArgumentParser(description="End-to-End Preprocessing, Quality Filtering & Speaker Split Pipeline.")
    parser.add_argument("--tamil-manifest", type=str, default="data/raw/tamil/sample_manifest.csv")
    parser.add_argument("--english-manifest", type=str, default="data/raw/english/sample_manifest.csv")
    parser.add_argument("--output-dir", type=str, default="data/processed")
    parser.add_argument("--target-sr", type=int, default=44100, help="Target audio sample rate (44100 for DAC codec).")
    parser.add_argument("--min-duration", type=float, default=2.0, help="Minimum post-VAD duration in seconds.")
    parser.add_argument("--max-duration", type=float, default=15.0, help="Maximum post-VAD duration in seconds.")
    parser.add_argument("--min-snr", type=float, default=15.0, help="Minimum estimated SNR in dB.")
    parser.add_argument("--target-lufs", type=float, default=-23.0, help="Target integrated loudness in LUFS.")
    parser.add_argument("--en-max-cer", type=float, default=0.15, help="Max CER for English (0.15 = 15%).")
    parser.add_argument("--ta-max-cer", type=float, default=0.45, help="Max CER for Tamil (0.45 = 45%).")
    parser.add_argument("--target-ta-clips", type=int, default=3650, help="Target clean Tamil clips.")
    parser.add_argument("--target-en-clips", type=int, default=2250, help="Target clean English clips.")
    parser.add_argument("--max-code-mixing", type=float, default=0.25, help="Max Latin char ratio in Tamil.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    parser.add_argument("--whisper-model", type=str, default="small", help="Whisper model size.")
    parser.add_argument("--whisper-device", type=str, default="cpu", help="Whisper inference device.")
    parser.add_argument("--whisper-compute", type=str, default="int8", help="Whisper compute type.")
    parser.add_argument("--num-workers", type=int, default=4, help="Number of CTranslate2 worker model replicas.")
    parser.add_argument("--cpu-threads-per-worker", type=int, default=2, help="CPU threads per CTranslate2 worker.")
    parser.add_argument("--batch-size", type=int, default=16, help="Batch size for concurrent processing.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_pipeline(args)

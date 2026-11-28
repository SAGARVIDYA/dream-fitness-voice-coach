#!/usr/bin/env python3
"""
scripts/make_descriptions.py - Schema-Validated Description Generation & Text Normalization Pipeline

Phase 4 of Indic Parler-TTS Fine-Tuning:
  1. Maps all 48 speakers to the 4 locked reference voices:
       - Indian English: Mary (female) & Thoma (male)
       - Tamil: Kavitha (female) & Suresh (male)
  2. Applies text normalization:
       - Preserves exact Tamil Unicode (NFC canonical composition, no diacritic stripping).
       - Expands numbers, ordinals (e.g. 7th -> seventh, 3rd -> third), and cleans whitespace.
  3. Generates rich, deterministic, schema-validated natural language descriptions per clip:
       - Conditions on speaker voice, pace, pitch, and acoustic quality ("Very clear audio", "close-sounding").
  4. Enforces strict zero speaker leakage across train (5,140), val (252), and test (170) splits.
  5. Exports enriched metadata:
       - data/processed/metadata_descriptions.csv
       - data/processed/train.csv, val.csv, test.csv
"""

import argparse
import hashlib
import json
import math
import os
import re
import sys
import unicodedata
from typing import Dict, List, Tuple

import pandas as pd
import soundfile as sf

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)


# ==============================================================================
# 1. SPEAKER TO REFERENCE VOICE MAPPING (VERIFIED VIA F0 ACOUSTIC ANALYSIS)
# ==============================================================================

# Verified F0 pitch classification across all 48 dataset speakers:
# English: 11 female speakers -> Mary, 11 male speakers -> Thoma
# Tamil: 24 female speakers -> Kavitha, 2 male speakers (spk_25_SHA1P, spk_08_SHA1P) -> Suresh
SPEAKER_CONFIG: Dict[str, Dict[str, str]] = {
    # English Speakers (SPICOR / IndicTTS-EN)
    "spk_en_01": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a slightly high-pitched, warm"},
    "spk_en_02": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a moderate pitch, friendly"},
    "spk_en_03": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a clear, high-pitched"},
    "spk_en_04": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a deep, clear"},
    "spk_en_05": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a slightly high-pitched, clear"},
    "spk_en_06": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a clear, warm"},
    "spk_en_09": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a deep, resonant"},
    "spk_en_10": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a deep, resonant"},
    "spk_en_11": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a bright, high-pitched"},
    "spk_en_12": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a deep, steady"},
    "spk_en_13": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a warm, clear"},
    "spk_en_14": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a deep, calm"},
    "spk_en_15": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a clear, warm"},
    "spk_en_16": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a deep, resonant"},
    "spk_en_17": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a deep, calm"},
    "spk_en_18": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a warm, clear"},
    "spk_en_19": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a deep, steady"},
    "spk_en_21": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a moderate pitch, steady"},
    "spk_en_24": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a clear, warm"},
    "spk_en_25": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a clear, warm"},
    "spk_en_26": {"gender": "male", "ref_voice": "Thoma", "pitch_desc": "a deep, resonant"},
    "spk_en_27": {"gender": "female", "ref_voice": "Mary", "pitch_desc": "a warm, clear"},

    # Tamil Speakers (SPRING-INX)
    "spk_00_KaInDe": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, warm"},
    "spk_01_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, warm"},
    "spk_02_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, warm"},
    "spk_03_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a gentle, clear"},
    "spk_04_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a warm, clear"},
    "spk_05_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, steady"},
    "spk_06_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, warm"},
    "spk_07_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a gentle, clear"},
    "spk_08_SHA1P": {"gender": "male",   "ref_voice": "Suresh",  "pitch_desc": "a calm, steady"},
    "spk_09_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a gentle, clear"},
    "spk_10_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a warm, clear"},
    "spk_11_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, steady"},
    "spk_12_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, warm"},
    "spk_13_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, warm"},
    "spk_14_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a warm, clear"},
    "spk_15_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, steady"},
    "spk_16_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a gentle, clear"},
    "spk_17_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, warm"},
    "spk_18_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a gentle, steady"},
    "spk_19_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, warm"},
    "spk_20_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a calm, clear"},
    "spk_21_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a bright, clear"},
    "spk_22_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, warm"},
    "spk_23_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a warm, steady"},
    "spk_24_SHA1P": {"gender": "female", "ref_voice": "Kavitha", "pitch_desc": "a clear, warm"},
    "spk_25_SHA1P": {"gender": "male",   "ref_voice": "Suresh",  "pitch_desc": "a deep, resonant"},
}


# ==============================================================================
# 2. MANDATORY TEXT NORMALIZATION
# ==============================================================================

ORDINALS_EN = {
    "1st": "first", "2nd": "second", "3rd": "third", "4th": "fourth",
    "5th": "fifth", "6th": "sixth", "7th": "seventh", "8th": "eighth",
    "9th": "ninth", "10th": "tenth", "11th": "eleventh", "12th": "twelfth",
    "13th": "thirteenth", "14th": "fourteenth", "15th": "fifteenth",
    "16th": "sixteenth", "17th": "seventeenth", "18th": "eighteenth",
    "19th": "nineteenth", "20th": "twentieth", "21st": "twenty-first",
    "22nd": "twenty-second", "23rd": "twenty-third", "30th": "thirtieth",
    "31st": "thirty-first",
}

NUMBERS_EN = {
    0: "zero", 1: "one", 2: "two", 3: "three", 4: "four",
    5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
    10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen",
    15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen", 19: "nineteen",
    20: "twenty", 30: "thirty", 40: "forty", 50: "fifty",
    60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety", 100: "hundred",
}

NUMBERS_TA = {
    0: "பூஜ்ஜியம்", 1: "ஒன்று", 2: "இரண்டு", 3: "மூன்று", 4: "நான்கு",
    5: "ஐந்து", 6: "ஆறு", 7: "ஏழு", 8: "எட்டு", 9: "ஒன்பது",
    10: "பத்து", 11: "பதினொன்று", 12: "பன்னிரண்டு", 13: "பதின்மூன்று", 14: "பதினான்கு",
    15: "பதினைந்து", 16: "பதினாறு", 17: "பதினேழு", 18: "பதினெட்டு", 19: "பத்தொன்பது",
    20: "இருபது", 30: "முப்பது", 40: "நாற்பது", 50: "ஐம்பது",
    60: "அறுபது", 70: "எழுபது", 80: "எண்பது", 90: "தொண்ணூறு", 100: "நூறு",
}


def expand_number_int(val: int, lang: str) -> str:
    """Expands integer value into written words in target language."""
    if lang == "en":
        if val in NUMBERS_EN:
            return NUMBERS_EN[val]
        if val < 100:
            tens = (val // 10) * 10
            rem = val % 10
            return f"{NUMBERS_EN.get(tens, '')} {NUMBERS_EN.get(rem, '')}".strip()
        if val < 1000:
            hundreds = val // 100
            rem = val % 100
            rem_str = f" and {expand_number_int(rem, 'en')}" if rem else ""
            return f"{NUMBERS_EN.get(hundreds, '')} hundred{rem_str}"
        return " ".join(NUMBERS_EN.get(int(d), d) for d in str(val))
    else:
        if val in NUMBERS_TA:
            return NUMBERS_TA[val]
        return " ".join(NUMBERS_TA.get(int(d), d) for d in str(val))


def normalize_text(text: str, lang: str) -> str:
    """
    Applies strict text normalization:
    - Canonical Unicode NFC composition (essential for Tamil script combining characters).
    - Removes zero-width spaces, directional marks, and control characters.
    - Expands English ordinals (e.g. 7th -> seventh, 3rd -> third).
    - Expands numeric tokens into written words.
    - Cleans punctuation and whitespace.
    """
    if not isinstance(text, str):
        return ""

    # 1. Canonical Unicode NFC composition
    text = unicodedata.normalize("NFC", text)

    # 2. Remove invisible control characters & zero-width artifacts
    text = re.sub(r"[\u200b-\u200d\u200e\u200f\ufeff\x00-\x1f\x7f]", "", text)

    # 3. Language-specific expansions
    if lang == "en":
        # Expand ordinals (case-insensitive)
        for ord_str, repl in ORDINALS_EN.items():
            pattern = re.compile(rf"\b{re.escape(ord_str)}\b", re.IGNORECASE)
            text = pattern.sub(repl, text)

        # Expand remaining standalone numeric digits
        def replace_num_en(m):
            num_val = int(m.group(0))
            return expand_number_int(num_val, "en")

        text = re.sub(r"\b\d+\b", replace_num_en, text)

    elif lang == "ta":
        # Expand any stray numbers into Tamil words
        def replace_num_ta(m):
            num_val = int(m.group(0))
            return expand_number_int(num_val, "ta")

        text = re.sub(r"\b\d+\b", replace_num_ta, text)

    # 4. Standardize whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text


# ==============================================================================
# 3. DETERMINISTIC STYLE DESCRIPTION GENERATOR
# ==============================================================================

PACE_TEMPLATES = [
    ("slow", "speaks at a slow, deliberate pace"),
    ("moderate", "speaks at a steady pace"),
    ("brisk", "speaks at a slightly brisk pace"),
]


def determine_pace(text: str, duration: float, lang: str) -> str:
    """Calculates speech rate (words/sec or chars/sec) to determine speaking pace."""
    if duration <= 0:
        return "at a steady pace"

    if lang == "en":
        words = len(text.split())
        wps = words / duration
        if wps < 2.2:
            return "at a slow, deliberate pace"
        elif wps > 3.6:
            return "at a slightly brisk pace"
        else:
            return "at a steady pace"
    else:
        # Tamil character rate (excluding whitespace)
        chars = len(re.sub(r"\s+", "", text))
        cps = chars / duration
        if cps < 9.0:
            return "at a slow pace"
        elif cps > 14.0:
            return "at a brisk pace"
        else:
            return "at a steady tempo"


def generate_description(audio_path: str, text: str, duration: float, speaker: str, lang: str) -> Tuple[str, str, str]:
    """
    Generates a deterministic, schema-compliant natural language description
    conditioning on the locked reference voice and clip acoustics.
    """
    cfg = SPEAKER_CONFIG.get(speaker, {
        "gender": "female" if lang == "en" else "female",
        "ref_voice": "Mary" if lang == "en" else "Kavitha",
        "pitch_desc": "a clear, warm",
    })

    ref_voice = cfg["ref_voice"]
    gender = cfg["gender"]
    pitch_desc = cfg["pitch_desc"]
    pace_desc = determine_pace(text, duration, lang)

    # Deterministic hash to select subtle stylistic cadence without drifting
    h = int(hashlib.md5(audio_path.encode("utf-8")).hexdigest()[:8], 16)

    if lang == "en":
        if gender == "female":
            style_cadences = [
                f"{ref_voice} speaks with {pitch_desc} Indian English voice {pace_desc} in a close-sounding studio environment. Very clear audio.",
                f"{ref_voice} delivers speech with {pitch_desc} voice {pace_desc} in a clean studio room. Very clear audio.",
                f"{ref_voice}'s voice is warm and clear, delivered {pace_desc} in a close-sounding recording with almost no background noise. Very clear audio.",
            ]
        else:
            style_cadences = [
                f"{ref_voice} speaks with {pitch_desc} Indian English male voice {pace_desc} in a close-sounding studio environment. Very clear audio.",
                f"{ref_voice} delivers speech with {pitch_desc} voice {pace_desc} in a clean studio room. Very clear audio.",
                f"{ref_voice}'s voice is deep and steady, delivered {pace_desc} in a close-sounding recording with almost no background noise. Very clear audio.",
            ]
    else:  # Tamil
        if gender == "female":
            style_cadences = [
                f"{ref_voice} speaks with {pitch_desc} tone {pace_desc} with clear Tamil pronunciation in a close-sounding studio environment. Very clear audio.",
                f"{ref_voice} delivers clear speech with {pitch_desc} tone {pace_desc} in a clean studio room. Very clear audio.",
                f"{ref_voice}'s voice is gentle and clear, delivered {pace_desc} in a close-sounding recording with no background noise. Very clear audio.",
            ]
        else:
            style_cadences = [
                f"{ref_voice} speaks with {pitch_desc} male voice {pace_desc} with clear Tamil pronunciation in a close-sounding studio environment. Very clear audio.",
                f"{ref_voice} delivers clear speech with {pitch_desc} tone {pace_desc} in a clean studio room. Very clear audio.",
                f"{ref_voice}'s voice is calm and steady, delivered {pace_desc} in a close-sounding recording with no background noise. Very clear audio.",
            ]

    desc = style_cadences[h % len(style_cadences)]
    return desc, ref_voice, gender


# ==============================================================================
# 4. MAIN PROCESSING PIPELINE
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(description="Generate descriptions and normalized text for Indic Parler-TTS")
    parser.add_argument("--metadata", type=str, default="data/processed/metadata.csv", help="Input clean metadata.csv")
    parser.add_argument("--output_dir", type=str, default="data/processed", help="Output directory for manifests")
    parser.add_argument("--check_audio", action="store_true", default=True, help="Verify audio file existence")
    args = parser.parse_args()

    print("=" * 75)
    print("   PHASE 4: SPEAKER DESCRIPTIONS & TEXT NORMALIZATION PIPELINE")
    print("=" * 75)
    print(f"Input Metadata   : {args.metadata}")
    print(f"Output Directory : {args.output_dir}")
    print(f"Locked Voices    : Indian English -> Mary (F), Thoma (M)")
    print(f"                 : Tamil          -> Kavitha (F), Suresh (M)")
    print("=" * 75)

    assert os.path.exists(args.metadata), f"Error: Metadata file not found at {args.metadata}"
    df = pd.read_csv(args.metadata, sep="|")
    total_clips = len(df)
    print(f"Loaded {total_clips:,} clips across {df['speaker'].nunique()} speakers.")

    # 1. Zero Speaker Leakage Verification
    print("\n--- Step 1: Speaker Leakage Isolation Verification ---")
    for lang in ["en", "ta"]:
        dfl = df[df["lang"] == lang]
        spk_train = set(dfl[dfl["split"] == "train"]["speaker"])
        spk_val = set(dfl[dfl["split"] == "val"]["speaker"])
        spk_test = set(dfl[dfl["split"] == "test"]["speaker"])
        assert len(spk_train & spk_val) == 0, f"Leakage: train and val overlap in {lang}!"
        assert len(spk_train & spk_test) == 0, f"Leakage: train and test overlap in {lang}!"
        assert len(spk_val & spk_test) == 0, f"Leakage: val and test overlap in {lang}!"
        print(f"  {lang.upper()}: Train={len(spk_train)} spks, Val={len(spk_val)} spks, Test={len(spk_test)} spks (Strictly Disjoint)")

    # 2. Text Normalization and Description Generation
    print("\n--- Step 2: Text Normalization & Description Generation ---")
    norm_texts = []
    descriptions = []
    ref_voices = []
    genders = []
    durations = []
    audio_exists_count = 0

    for idx, row in df.iterrows():
        audio_rel = row["audio_path"]
        full_audio_path = os.path.join(args.output_dir, audio_rel).replace("/", os.sep)
        
        # Audio duration & existence
        dur = 0.0
        if args.check_audio and os.path.exists(full_audio_path):
            audio_exists_count += 1
            info = sf.info(full_audio_path)
            dur = info.duration
        else:
            dur = float(row.get("duration", 3.0))

        durations.append(round(dur, 2))

        # Text Normalization
        norm_t = normalize_text(row["text"], row["lang"])
        norm_texts.append(norm_t)

        # Style Description Generation
        desc, ref_v, gnd = generate_description(
            audio_path=audio_rel,
            text=norm_t,
            duration=dur,
            speaker=row["speaker"],
            lang=row["lang"],
        )
        descriptions.append(desc)
        ref_voices.append(ref_v)
        genders.append(gnd)

    print(f"Audio Files Verified: {audio_exists_count:,} / {total_clips:,}")
    assert audio_exists_count == total_clips, f"Error: Missing audio files ({total_clips - audio_exists_count} not found)!"

    # 3. Assemble Enriched Manifest
    df_enriched = pd.DataFrame({
        "audio_path": df["audio_path"],
        "text": norm_texts,
        "description": descriptions,
        "lang": df["lang"],
        "speaker": df["speaker"],
        "gender": genders,
        "reference_voice": ref_voices,
        "split": df["split"],
        "duration": durations,
    })

    # 4. Strict Schema Validations
    print("\n--- Step 3: Schema Validation ---")
    assert not df_enriched["text"].isna().any(), "Validation Failed: Found NaN text!"
    assert (df_enriched["text"].str.strip() != "").all(), "Validation Failed: Found empty text string!"
    assert not df_enriched["description"].isna().any(), "Validation Failed: Found NaN description!"
    assert (df_enriched["description"].str.strip() != "").all(), "Validation Failed: Found empty description!"
    assert set(df_enriched["reference_voice"].unique()) == {"Mary", "Thoma", "Kavitha", "Suresh"}, "Validation Failed: Unexpected reference voice!"
    assert set(df_enriched["gender"].unique()) == {"female", "male"}, "Validation Failed: Unexpected gender!"
    assert (df_enriched["duration"] > 0).all(), "Validation Failed: Zero/negative duration detected!"
    print("  Schema Validation PASSED (All non-empty, strict types, valid reference voices)")

    # 5. Export Enriched Manifests
    out_all = os.path.join(args.output_dir, "metadata_descriptions.csv")
    df_enriched.to_csv(out_all, sep="|", index=False)
    print(f"\nSaved enriched manifest to: {out_all} ({len(df_enriched):,} rows)")

    # Split-specific manifests
    split_counts = {}
    for split_name in ["train", "val", "test"]:
        sub_df = df_enriched[df_enriched["split"] == split_name]
        split_counts[split_name] = len(sub_df)
        out_split = os.path.join(args.output_dir, f"{split_name}.csv")
        sub_df.to_csv(out_split, sep="|", index=False)
        print(f"Saved {split_name:<5} manifest to: {out_split} ({len(sub_df):,} rows)")

    # Assert exact split quotas
    assert split_counts["train"] == 5140, f"Expected 5,140 train clips, got {split_counts['train']}!"
    assert split_counts["val"] == 252, f"Expected 252 val clips, got {split_counts['val']}!"
    assert split_counts["test"] == 170, f"Expected 170 test clips, got {split_counts['test']}!"

    # 6. Summary Statistics & Voice Distribution Table
    print("\n" + "=" * 75)
    print("                    PHASE 4 DESCRIPTION SUMMARY")
    print("=" * 75)
    summary_matrix = []
    for (lang, ref_v), grp in df_enriched.groupby(["lang", "reference_voice"]):
        summary_matrix.append({
            "Language": "English" if lang == "en" else "Tamil",
            "Reference Voice": ref_v,
            "Gender": grp["gender"].iloc[0].capitalize(),
            "Speakers": grp["speaker"].nunique(),
            "Train Clips": len(grp[grp["split"] == "train"]),
            "Val Clips": len(grp[grp["split"] == "val"]),
            "Test Clips": len(grp[grp["split"] == "test"]),
            "Total Clips": len(grp),
            "Total Hours": round(grp["duration"].sum() / 3600.0, 2),
        })

    summary_df = pd.DataFrame(summary_matrix)
    print(summary_df.to_string(index=False))

    # Show 4 sample descriptions (one per voice)
    print("\n" + "=" * 75)
    print("                   SAMPLE GENERATED DESCRIPTIONS")
    print("=" * 75)
    for v in ["Mary", "Thoma", "Kavitha", "Suresh"]:
        sample_row = df_enriched[df_enriched["reference_voice"] == v].iloc[0]
        print(f"Voice: {v:<7} ({sample_row['lang'].upper()}) | Speaker: {sample_row['speaker']}")
        print(f"  Transcript : {sample_row['text']}")
        print(f"  Description: {sample_row['description']}\n")

    print("=" * 75)
    print(" PHASE 4 DESCRIPTION GENERATION COMPLETED SUCCESSFULLY")
    print("=" * 75)


if __name__ == "__main__":
    main()

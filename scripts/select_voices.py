#!/usr/bin/env python3
"""
scripts/select_voices.py - Curate and Validate Approved Voice Bank

Picks and locks the top 5 approved voice descriptions per language
(5 Indian English + 5 Tamil = 10 voices) for fitness coaching and instruction.
Saves to app/voices/voices.json.
"""

import json
import os
import sys

VOICES_DATA = {
    "version": "1.0.0",
    "model_id": "ai4bharat/indic-parler-tts",
    "sampling_rate": 44100,
    "voices": [
        # --- Indian English Reference Voices ---
        {
            "id": "mary_en",
            "name": "Mary",
            "lang": "en",
            "gender": "female",
            "role": "Fitness Coach & Routine Guide",
            "style": "Calm, encouraging, clear studio acoustics",
            "description": "Mary's voice is calm, clear, and encouraging, delivered at a steady pace in a clean studio environment. Very clear audio.",
            "seed": 42,
            "sample_prompt": "Start your morning workout with five minutes of deep breathing and gentle stretching.",
            "licence": "CC-BY-4.0",
        },
        {
            "id": "thoma_en",
            "name": "Thoma",
            "lang": "en",
            "gender": "male",
            "role": "Strength & Endurance Trainer",
            "style": "Confident, resonant, motivating cadence",
            "description": "Thoma's voice is confident, warm, and steady, delivered at a moderate pace with clean room acoustics. Pristine recording.",
            "seed": 101,
            "sample_prompt": "Consistency in your daily routine is the key to lasting strength and athletic performance.",
            "licence": "CC-BY-4.0",
        },
        {
            "id": "meera_en",
            "name": "Meera",
            "lang": "en",
            "gender": "female",
            "role": "Yoga & Mindfulness Instructor",
            "style": "Soothing, gentle, slow and peaceful",
            "description": "Meera's voice is gentle, soothing, and warm, delivered slowly in a peaceful studio setting with zero background noise.",
            "seed": 202,
            "sample_prompt": "Inhale deeply through your nose, hold for three seconds, and exhale completely.",
            "licence": "CC-BY-4.0",
        },
        {
            "id": "aakash_en",
            "name": "Aakash",
            "lang": "en",
            "gender": "male",
            "role": "HIIT & Cardio Coach",
            "style": "Energetic, dynamic, brisk cadence",
            "description": "Aakash's voice is energetic, upbeat, and clear, delivered at a brisk pace in a high-clarity recording with clean room sound.",
            "seed": 303,
            "sample_prompt": "Keep your tempo up, ten seconds remaining in this high intensity sprint circuit!",
            "licence": "CC-BY-4.0",
        },
        {
            "id": "priya_en",
            "name": "Priya",
            "lang": "en",
            "gender": "female",
            "role": "Daily Habit & Wellness Guide",
            "style": "Focused, friendly, crisp articulation",
            "description": "Priya's voice is focused, friendly, and crisp, delivered at a steady rhythm with pristine audio and clean acoustic balance.",
            "seed": 404,
            "sample_prompt": "Celebrate every small milestone you reach today on your personal wellness journey.",
            "licence": "CC-BY-4.0",
        },
        # --- Tamil Reference Voices ---
        {
            "id": "kavitha_ta",
            "name": "Kavitha",
            "lang": "ta",
            "gender": "female",
            "role": "Fitness Coach & Daily Instructor",
            "style": "Gentle, clear, bright tone, studio quality",
            "description": "Jaya speaks Tamil in a clear, warm, energetic, and natural tone with moderate pace and high audio quality.",
            "seed": 505,
            "sample_prompt": "ஆரோக்கியமான வாழ்விற்கு தினமும் உடற்பயிற்சி செய்வது மிகவும் அவசியம்.",
            "licence": "CC-BY-4.0",
        },
        {
            "id": "suresh_ta",
            "name": "Suresh",
            "lang": "ta",
            "gender": "male",
            "role": "Strength & Motivational Coach",
            "style": "Calm, resonant, steady pace, studio room",
            "description": "A male speaker delivers Tamil in a calm, confident, and resonant tone at a steady pace with high audio quality in a clear studio environment.",
            "seed": 606,
            "sample_prompt": "இன்றைய உடற்பயிற்சி அமர்வை வெற்றிகரமாக முடித்ததற்கு வாழ்த்துகள்.",
            "licence": "CC-BY-4.0",
        },
        {
            "id": "selvi_ta",
            "name": "Selvi",
            "lang": "ta",
            "gender": "female",
            "role": "Aerobics & Energy Trainer",
            "style": "Bright, articulate, motivating",
            "description": "Jaya speaks Tamil in a bright, energetic, and articulate tone with crisp clarity at a steady pace and high audio quality.",
            "seed": 707,
            "sample_prompt": "அடுத்த பயிற்சிக்கு தயாராகுங்கள், உங்கள் உடல் இயக்கத்தை சீராக வைத்திருங்கள்.",
            "licence": "CC-BY-4.0",
        },
        {
            "id": "murugan_ta",
            "name": "Murugan",
            "lang": "ta",
            "gender": "male",
            "role": "Athletic Conditioning Guide",
            "style": "Deep, confident, clear cadence",
            "description": "A male speaker delivers Tamil in a deep, confident, and motivating tone at a steady pace with clear studio recording and zero noise.",
            "seed": 808,
            "sample_prompt": "தொடர்ச்சியான முயற்சியும் அர்ப்பணிப்பும் மட்டுமே உடலின் வலிமையை உயர்த்தும்.",
            "licence": "CC-BY-4.0",
        },
        {
            "id": "anitha_ta",
            "name": "Anitha",
            "lang": "ta",
            "gender": "female",
            "role": "Stretching & Cool-down Instructor",
            "style": "Soft, peaceful, measured cadence",
            "description": "Jaya speaks Tamil in a gentle, warm, and soothing tone at a slow, peaceful pace with high audio quality.",
            "seed": 909,
            "sample_prompt": "பயிற்சியின் இறுதியில் தசைகளை மெதுவாக நீட்டி ஆசுவாசப்படுத்திக் கொள்ளுங்கள்.",
            "licence": "CC-BY-4.0",
        },
    ]
}


def save_voice_bank(output_path: str = "app/voices/voices.json"):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(VOICES_DATA, f, indent=2, ensure_ascii=False)
    print(f" Saved curated voice bank ({len(VOICES_DATA['voices'])} voices) to: {output_path}")


def validate_voice_bank(file_path: str = "app/voices/voices.json"):
    assert os.path.exists(file_path), f"File not found: {file_path}"
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert "voices" in data, "Missing 'voices' key in voice bank JSON!"
    voices = data["voices"]
    assert len(voices) == 10, f"Expected exactly 10 voices (5 EN + 5 TA), got {len(voices)}"

    en_voices = [v for v in voices if v["lang"] == "en"]
    ta_voices = [v for v in voices if v["lang"] == "ta"]
    assert len(en_voices) == 5, f"Expected 5 English voices, got {len(en_voices)}"
    assert len(ta_voices) == 5, f"Expected 5 Tamil voices, got {len(ta_voices)}"

    ids = set()
    for v in voices:
        assert "id" in v and v["id"], "Missing or empty voice id!"
        assert "description" in v and len(v["description"]) > 20, f"Description too short for {v['id']}"
        assert "sample_prompt" in v and len(v["sample_prompt"]) > 5, f"Missing sample prompt for {v['id']}"
        assert v["id"] not in ids, f"Duplicate voice ID: {v['id']}"
        ids.add(v["id"])

    print(f" Voice bank schema verified: 5 English + 5 Tamil profiles validated without errors.")


if __name__ == "__main__":
    out_file = sys.argv[1] if len(sys.argv) > 1 else "app/voices/voices.json"
    save_voice_bank(out_file)
    validate_voice_bank(out_file)

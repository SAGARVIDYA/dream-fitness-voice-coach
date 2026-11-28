import os, sys, hashlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import soundfile as sf, numpy as np
from scipy.signal import resample
from faster_whisper import WhisperModel
from app.text_norm import normalize_text

whisper = WhisperModel("tiny", device="cpu", compute_type="int8")

test_items = [
    ("thoma_en", "Build your chest with flat barbell bench press and incline dumbbell presses!"),
    ("thoma_en", "Grow bigger biceps with strict barbell curls and incline dumbbell hammer curls!"),
    ("thoma_en", "Dream Fitness Anna Nagar is located on second Avenue near Roundtana with free trial!"),
    ("aakash_en", "Sprint in 3, 2, 1! Drive your knees high, pump your arms, and leave everything on the floor!"),
    ("thoma_en", "Dream Fitness Anna Nagar is open daily from five thirty morning to ten thirty!"),
]

print("=== WHISPER TRANSCRIPTION VERIFICATION ===")
for vid, raw in test_items:
    clean = normalize_text(raw, lang="en")
    k = hashlib.sha256(f"{vid}|{clean}|1.00".encode("utf-8")).hexdigest()
    wav_p = f"outputs/tts_cache/{k}.wav"
    audio, sr = sf.read(wav_p)
    audio_16k = resample(audio, int(len(audio)*16000/sr)).astype("float32")
    segs, _ = whisper.transcribe(audio_16k, language="en")
    trans = " ".join(s.text.strip() for s in segs)
    dur = round(len(audio) / sr, 2)
    print(f"[{vid}] {dur}s | Expected: '{clean}'")
    print(f"  -> Transcribed: '{trans}'\n")

import os, sys, json, soundfile as sf

cache_dir = "outputs/tts_cache"

print("Inspecting cached audio files in outputs/tts_cache:")
for f in os.listdir(cache_dir):
    if f.endswith(".json") and not f.startswith("temp"):
        with open(os.path.join(cache_dir, f), "r", encoding="utf-8") as fp:
            data = json.load(fp)
        wav_path = os.path.join(cache_dir, f.replace(".json", ".wav"))
        if os.path.exists(wav_path):
            info = sf.info(wav_path)
            voice = data.get("voice", "unknown")
            text = data.get("clean_text", "")
            dur = round(info.duration, 2)
            if "leg day" in text.lower() or "லெக் டே" in text:
                print(f"[{voice}] dur={dur}s | frames={info.frames} | '{text[:50]}...'")

import os, json, soundfile as sf

cache_dir = "outputs/tts_cache"
files = [f for f in os.listdir(cache_dir) if f.endswith(".json") and not f.startswith("temp")]

print(f"Total entries in cache: {len(files)}")
ta_clips = []

for jf in files:
    jp = os.path.join(cache_dir, jf)
    wp = os.path.join(cache_dir, jf.replace(".json", ".wav"))
    if not os.path.exists(wp):
        continue
    with open(jp, "r", encoding="utf-8") as f:
        meta = json.load(f)
    
    info = sf.info(wp)
    dur = round(info.duration, 2)
    voice = meta.get("voice", "unknown")
    text = meta.get("clean_text", "")
    words = len(text.split())
    if "ta" in voice:
        ta_clips.append((voice, dur, words, text))

# Deduplicate by (voice, text)
seen = set()
unique_ta = []
for v, d, w, t in ta_clips:
    if (v, t) not in seen:
        seen.add((v, t))
        unique_ta.append((v, d, w, t))

print(f"\nUnique Tamil clips in cache: {len(unique_ta)}")
for v, d, w, t in sorted(unique_ta, key=lambda x: x[1]):
    print(f"[{v}] dur={d}s | words={w} | '{t[:60]}...'")

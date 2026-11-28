import os, json, soundfile as sf

cache_dir = "outputs/tts_cache"
files = [f for f in os.listdir(cache_dir) if f.endswith(".json") and not f.startswith("temp")]

print(f"Total entries in cache: {len(files)}")
short_clips = []
long_clips = []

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
    wps = round(words / dur, 2) if dur > 0 else 0
    
    # Check if suspiciously fast/short (words per second > 3.8 is likely clipped)
    if wps > 3.5 and words >= 8:
        short_clips.append((voice, dur, words, wps, text))

print(f"\nPotentially clipped clips (WPS > 3.5, words >= 8): {len(short_clips)}")
for v, d, w, r, t in short_clips[:20]:
    print(f"[{v}] dur={d}s | words={w} | wps={r} | '{t}'")

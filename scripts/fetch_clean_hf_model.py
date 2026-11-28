import os
import sys
import time
import requests

HF_TOKEN = os.environ.get("HF_TOKEN", "")
BASE_URL = "https://huggingface.co/ai4bharat/indic-parler-tts/resolve/main"
DEST_DIR = "outputs/clean_model"

FILES = [
    "config.json",
    "generation_config.json",
    "preprocessor_config.json",
    "special_tokens_map.json",
    "tokenizer.json",
    "tokenizer.model",
    "tokenizer_config.json",
    "model.safetensors",
]

def download_file(filename):
    dest_path = os.path.join(DEST_DIR, filename)
    url = f"{BASE_URL}/{filename}"
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}

    if os.path.exists(dest_path) and filename != "model.safetensors" and os.path.getsize(dest_path) > 0:
        print(f"  [EXISTS] {filename} ({os.path.getsize(dest_path):,} bytes)")
        return

    print(f"  [DOWNLOADING] {filename} from {url} ...")
    t0 = time.time()
    with requests.get(url, headers=headers, stream=True, timeout=60) as r:
        r.raise_for_status()
        total_size = int(r.headers.get("content-length", 0))
        downloaded = 0
        last_log = t0

        part_path = dest_path + ".part"
        with open(part_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8 * 1024 * 1024):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    now = time.time()
                    if now - last_log > 5:
                        speed_mb = (downloaded / (1024 * 1024)) / (now - t0)
                        pct = (downloaded / total_size * 100) if total_size > 0 else 0
                        print(f"    -> {downloaded // (1024*1024):,} / {total_size // (1024*1024):,} MB ({pct:.1f}%) | {speed_mb:.1f} MB/s")
                        last_log = now

        if os.path.exists(dest_path):
            os.remove(dest_path)
        os.rename(part_path, dest_path)

    elapsed = time.time() - t0
    final_size = os.path.getsize(dest_path)
    print(f"  [COMPLETE] {filename}: {final_size:,} bytes in {elapsed:.1f}s ({(final_size/(1024*1024))/max(elapsed, 0.1):.1f} MB/s)")

def main():
    os.makedirs(DEST_DIR, exist_ok=True)
    print("=" * 70)
    print("   DOWNLOADING CLEAN PRE-TRAINED AI4BHARAT INDIC PARLER-TTS")
    print("=" * 70)
    for f in FILES:
        download_file(f)
    print("=" * 70)
    print("   ALL FILES SUCCESSFULLY DOWNLOADED!")
    print("=" * 70)

if __name__ == "__main__":
    main()

import os
import sys
import time
from huggingface_hub import hf_hub_url, get_session

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

REPO_ID = "ai4bharat/indic-parler-tts"
HF_TOKEN = os.environ.get("HF_TOKEN", "")
DEST_FILE = "outputs/clean_model/model.safetensors"
PART_FILE = DEST_FILE + ".downloading"

def main():
    os.makedirs(os.path.dirname(DEST_FILE), exist_ok=True)
    if os.path.exists(DEST_FILE) and os.path.getsize(DEST_FILE) == 3751321772:
        print(f"Clean model already downloaded: {DEST_FILE} (3,751,321,772 bytes)")
        return

    url = hf_hub_url(REPO_ID, "model.safetensors")
    print(f"Connecting to Hugging Face CDN for {REPO_ID}...")
    session = get_session()
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    
    t0 = time.time()
    with session.get(url, headers=headers, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        total_size = int(resp.headers.get("content-length", 3751321772))
        print(f"Total model size: {total_size:,} bytes ({total_size / (1024**3):.2f} GB)")

        downloaded = 0
        last_print = t0
        chunk_size = 4 * 1024 * 1024  # 4 MB chunks

        with open(PART_FILE, "wb") as f:
            for chunk in resp.iter_content(chunk_size=chunk_size):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    now = time.time()
                    if now - last_print >= 5:
                        elapsed = now - t0
                        speed_mb = (downloaded / (1024 * 1024)) / elapsed
                        pct = (downloaded / total_size) * 100
                        print(f"[{downloaded // (1024*1024):4d} / {total_size // (1024*1024)} MB] ({pct:5.1f}%) | {speed_mb:5.1f} MB/s | {elapsed:4.0f}s elapsed")
                        last_print = now

    if os.path.exists(DEST_FILE):
        os.remove(DEST_FILE)
    os.rename(PART_FILE, DEST_FILE)
    total_time = time.time() - t0
    final_size = os.path.getsize(DEST_FILE)
    print(f"SUCCESS: Saved {DEST_FILE} ({final_size:,} bytes) in {total_time:.1f}s!")

if __name__ == "__main__":
    main()

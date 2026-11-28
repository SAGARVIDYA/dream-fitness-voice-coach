import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from huggingface_hub import hf_hub_url, get_session

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

REPO_ID = "ai4bharat/indic-parler-tts"
HF_TOKEN = os.environ.get("HF_TOKEN", "")
DEST_FILE = "outputs/clean_model/model.safetensors"
PART_FILE = DEST_FILE + ".downloading"
TOTAL_SIZE = 3751321772
NUM_WORKERS = 16

def download_range(part_idx, start_byte, end_byte, url, session, headers, out_path, progress_tracker):
    range_header = {"Range": f"bytes={start_byte}-{end_byte}"}
    req_headers = {**headers, **range_header}
    
    with session.get(url, headers=req_headers, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with open(out_path, "r+b") as f:
            f.seek(start_byte)
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
                    progress_tracker["downloaded"] += len(chunk)
    return part_idx

def main():
    os.makedirs(os.path.dirname(DEST_FILE), exist_ok=True)
    if os.path.exists(DEST_FILE) and os.path.getsize(DEST_FILE) == TOTAL_SIZE:
        print(f"Clean model already downloaded: {DEST_FILE} ({TOTAL_SIZE:,} bytes)")
        return

    url = hf_hub_url(REPO_ID, "model.safetensors")
    print("=" * 75)
    print(f"   PARALLEL ACCELERATED DOWNLOADER ({NUM_WORKERS} WORKERS)")
    print(f"   Target: {REPO_ID}/model.safetensors ({TOTAL_SIZE / (1024**3):.2f} GB)")
    print("=" * 75)

    session = get_session()
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}

    # Pre-allocate sparse/empty file
    print(f"Pre-allocating {TOTAL_SIZE:,} bytes on disk...")
    with open(PART_FILE, "wb") as f:
        f.truncate(TOTAL_SIZE)

    chunk_size = (TOTAL_SIZE + NUM_WORKERS - 1) // NUM_WORKERS
    ranges = []
    for i in range(NUM_WORKERS):
        start = i * chunk_size
        end = min(start + chunk_size - 1, TOTAL_SIZE - 1)
        if start <= end:
            ranges.append((i, start, end))

    print(f"Divided into {len(ranges)} chunks of ~{chunk_size // (1024*1024)} MB each.")
    t0 = time.time()
    progress_tracker = {"downloaded": 0}

    with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
        futures = {
            executor.submit(
                download_range,
                idx,
                start,
                end,
                url,
                session,
                headers,
                PART_FILE,
                progress_tracker
            ): idx
            for idx, start, end in ranges
        }

        while any(not f.done() for f in futures):
            time.sleep(5)
            elapsed = time.time() - t0
            dl_mb = progress_tracker["downloaded"] / (1024 * 1024)
            pct = (progress_tracker["downloaded"] / TOTAL_SIZE) * 100
            speed = dl_mb / max(elapsed, 0.1)
            eta = (TOTAL_SIZE - progress_tracker["downloaded"]) / (speed * 1024 * 1024) if speed > 0 else 0
            print(f"[{dl_mb:5.0f} / {TOTAL_SIZE//(1024*1024)} MB] ({pct:5.1f}%) | Speed: {speed:5.1f} MB/s | ETA: {eta:3.0f}s")

        for f in as_completed(futures):
            f.result()

    if os.path.exists(DEST_FILE):
        os.remove(DEST_FILE)
    os.rename(PART_FILE, DEST_FILE)

    total_time = time.time() - t0
    final_size = os.path.getsize(DEST_FILE)
    print("=" * 75)
    print(f"SUCCESS: Downloaded {DEST_FILE} ({final_size:,} bytes) in {total_time:.1f}s ({final_size/(1024*1024)/total_time:.1f} MB/s)!")
    print("=" * 75)

if __name__ == "__main__":
    main()

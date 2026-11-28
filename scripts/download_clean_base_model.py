import os
import sys
import time
from huggingface_hub import hf_hub_download

REPO_ID = "ai4bharat/indic-parler-tts"
HF_TOKEN = os.environ.get("HF_TOKEN", "")
DEST_DIR = "outputs/clean_base_model"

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

def main():
    os.makedirs(DEST_DIR, exist_ok=True)
    print(f"Downloading pristine pre-trained weights from {REPO_ID} to {DEST_DIR}...")
    t0 = time.time()
    for filename in FILES:
        dest_path = os.path.join(DEST_DIR, filename)
        if os.path.exists(dest_path) and os.path.getsize(dest_path) > 0:
            print(f"  [EXISTS] {filename} ({os.path.getsize(dest_path) // 1024:,} KB)")
            continue
        print(f"  [DOWNLOADING] {filename} ...")
        t_start = time.time()
        downloaded = hf_hub_download(
            repo_id=REPO_ID,
            filename=filename,
            token=HF_TOKEN,
            local_dir=DEST_DIR,
            local_dir_use_symlinks=False,
        )
        elapsed = time.time() - t_start
        print(f"  -> Done {filename} in {elapsed:.1f}s ({os.path.getsize(downloaded) // 1024:,} KB)")
    print(f"All files downloaded in {time.time() - t0:.1f}s!")

if __name__ == "__main__":
    main()

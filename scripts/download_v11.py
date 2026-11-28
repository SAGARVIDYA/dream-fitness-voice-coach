import os
import sys
import shutil

os.environ["KAGGLE_CONFIG_DIR"] = r"e:\LL\.kaggle"
from kaggle.api.kaggle_api_extended import KaggleApi

def main():
    api = KaggleApi()
    api.authenticate()

    dest_dir = r"e:\LL\outputs\kaggle_train_download"
    print(f"Resuming download of Version 11 outputs into {dest_dir} (quiet=True, lean stream)...")
    
    # Download with file_pattern to resume model.safetensors cleanly
    api.kernels_output(
        "vidyasagar7778878/run-parler-pilot-from-vs-code",
        path=dest_dir,
        file_pattern="model.safetensors",
        quiet=True,
    )
    print("Download of model.safetensors completed successfully!")

    # Synchronize to outputs/best_model
    src_model = os.path.join(dest_dir, "outputs", "best_model")
    dst_model = r"e:\LL\outputs\best_model"
    
    print(f"Synchronizing from {src_model} to {dst_model}...")
    for item in os.listdir(src_model):
        s = os.path.join(src_model, item)
        d = os.path.join(dst_model, item)
        if os.path.isfile(s) and not item.endswith(".kaggle-partial"):
            shutil.copy2(s, d)
            print(f"  Copied {item} ({os.path.getsize(s):,} bytes)")

    print("Synchronization complete!")

if __name__ == "__main__":
    main()

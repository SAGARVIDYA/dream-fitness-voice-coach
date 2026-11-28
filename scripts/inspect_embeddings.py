import torch
from transformers import AutoTokenizer, AutoConfig
import json

# Check config of outputs/best_model
with open("outputs/best_model/config.json", "r") as f:
    cfg = json.load(f)

print("outputs/best_model config.json:")
print("  vocab_size:", cfg.get("vocab_size"))
print("  text_encoder vocab_size:", cfg.get("text_encoder", {}).get("vocab_size"))

# Check weights in pytorch_model.bin
weights = torch.load("outputs/best_model/pytorch_model.bin", map_location="cpu", weights_only=False)
for k, v in weights.items():
    if "embed" in k and "shared" in k:
        print(f"  Weight key: {k}, shape: {v.shape}")
    elif "text_encoder" in k and "embed" in k:
        print(f"  Weight key: {k}, shape: {v.shape}")

print("Done.")

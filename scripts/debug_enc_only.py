import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

import torch
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

print("Step 1: Loading model with low_cpu_mem_usage=True...")
m = ParlerTTSForConditionalGeneration.from_pretrained(
    'outputs/best_model',
    torch_dtype=torch.float32,
    use_safetensors=False,
    low_cpu_mem_usage=True
)
m.eval()
print("Step 2: Model loaded.")

tok = AutoTokenizer.from_pretrained('outputs/desc_tokenizer')
desc = "Thoma's voice is confident, warm, and steady, delivered at a moderate pace with clean room acoustics. Pristine recording."
inputs = tok(desc, return_tensors='pt')
print("Step 3: Tokens:", inputs.input_ids)
print("Step 4: Running text_encoder forward...")
with torch.no_grad():
    res = m.text_encoder(**inputs)
print("Step 5: text_encoder forward success! Shape:", res.last_hidden_state.shape)

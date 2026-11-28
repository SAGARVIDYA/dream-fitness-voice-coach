#!/usr/bin/env python3
"""
scripts/train_parler.py - Main Combined Tamil + Indian English Fine-Tuning Pipeline

Fine-tunes ai4bharat/indic-parler-tts on pre-encoded 44.1 kHz DAC tokens
across 4 locked reference voices (Mary, Thoma, Kavitha, Suresh).

Hardware Constraints (Kaggle Tesla T4 / P100 16 GB VRAM):
- Strict FP32 precision (use_bfloat16: False, fp16: False)
- sys.modules["tensorflow"] = None / USE_TF="0" guard
- batch_size=1, gradient_accumulation_steps=8 (effective batch size 8)
- Gradient checkpointing enabled
- bitsandbytes 8-bit AdamW (or standard AdamW in FP32)
- Cosine LR schedule with 5% warmup (lr=2e-5)
- Validation evaluation & checkpointing every 250 steps
- Top-2 best + latest checkpoint retention
- Mid-training 4-voice audio sample synthesis
"""

import argparse
import gc
import json
import math
import os
import shutil
import sys
import time
import zipfile
from typing import Dict, List, Optional, Tuple

# Step 0: Enforce strict torch environment & prevent TF GPU memory allocation
os.environ["USE_TF"] = "0"
os.environ["USE_TORCH"] = "1"
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
sys.modules["tensorflow"] = None

import numpy as np
import pandas as pd
import soundfile as sf
import torch
from torch.utils.data import DataLoader, Dataset
from transformers import AutoTokenizer, get_cosine_schedule_with_warmup

# Ensure unbuffered stdout
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)


# -----------------------------------------------------------------------------
# Dataset Definition
# -----------------------------------------------------------------------------
class PreEncodedParlerDataset(Dataset):
    """
    Loads pre-tokenized text and pre-encoded DAC audio tokens from disk.
    Avoids loading raw WAV files and running DAC encoder in VRAM during training.
    """
    def __init__(
        self,
        manifest_csv: str,
        tokens_dir: str,
        desc_tokenizer,
        prompt_tokenizer,
        max_desc_len: int = 128,
        max_prompt_len: int = 256,
        max_audio_len: int = 1500,  # ~17.4 seconds at 86.13 fps
    ):
        self.df = pd.read_csv(manifest_csv, sep="|")
        self.tokens_dir = tokens_dir
        self.desc_tokenizer = desc_tokenizer
        self.prompt_tokenizer = prompt_tokenizer
        self.max_desc_len = max_desc_len
        self.max_prompt_len = max_prompt_len
        self.max_audio_len = max_audio_len

        # Validate that tokens exist
        valid_indices = []
        for idx, row in self.df.iterrows():
            bname = os.path.splitext(os.path.basename(row["audio_path"]))[0]
            tpath = os.path.join(self.tokens_dir, f"{bname}.pt")
            if os.path.exists(tpath):
                valid_indices.append(idx)
        
        if len(valid_indices) < len(self.df):
            print(f"Warning: {len(self.df) - len(valid_indices)} token files missing from {tokens_dir}")
            self.df = self.df.iloc[valid_indices].reset_index(drop=True)
            
        print(f"Loaded {len(self.df):,} valid samples from {manifest_csv}")

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        row = self.df.iloc[idx]
        text = str(row["text"]).strip()
        desc = str(row["description"]).strip()
        bname = os.path.splitext(os.path.basename(row["audio_path"]))[0]
        tpath = os.path.join(self.tokens_dir, f"{bname}.pt")

        # Load pre-encoded DAC tokens: shape (seq_len, 9) in torch.int16
        tokens = torch.load(tpath, map_location="cpu").long()
        if tokens.shape[0] > self.max_audio_len:
            tokens = tokens[:self.max_audio_len, :]

        # Tokenize description
        desc_enc = self.desc_tokenizer(
            desc,
            max_length=self.max_desc_len,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )

        # Tokenize prompt text
        prompt_enc = self.prompt_tokenizer(
            text,
            max_length=self.max_prompt_len,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )

        return {
            "input_ids": desc_enc.input_ids.squeeze(0),
            "attention_mask": desc_enc.attention_mask.squeeze(0),
            "prompt_input_ids": prompt_enc.input_ids.squeeze(0),
            "prompt_attention_mask": prompt_enc.attention_mask.squeeze(0),
            "labels": tokens,  # (seq_len, 9)
            "reference_voice": row.get("reference_voice", "Unknown"),
            "lang": row.get("lang", "Unknown"),
        }


def collate_fn_batch1(batch: List[Dict[str, torch.Tensor]]) -> Dict[str, torch.Tensor]:
    """Collate function optimized for batch_size=1 (no audio padding required)."""
    item = batch[0]
    return {
        "input_ids": item["input_ids"].unsqueeze(0),
        "attention_mask": item["attention_mask"].unsqueeze(0),
        "prompt_input_ids": item["prompt_input_ids"].unsqueeze(0),
        "prompt_attention_mask": item["prompt_attention_mask"].unsqueeze(0),
        "labels": item["labels"].unsqueeze(0),  # (1, seq_len, 9)
        "reference_voice": item["reference_voice"],
        "lang": item["lang"],
    }


# -----------------------------------------------------------------------------
# Evaluation & Synthesis Function
# -----------------------------------------------------------------------------
REFERENCE_SAMPLES = [
    {
        "name": "mary_en",
        "lang": "en",
        "voice": "Mary",
        "text": "Start your morning workout with five minutes of deep breathing and light stretching.",
        "desc": "Mary's voice is calm, clear, and encouraging, delivered at a steady pace in a clean studio environment.",
    },
    {
        "name": "thoma_en",
        "lang": "en",
        "voice": "Thoma",
        "text": "Consistency in your daily routine is the key to lasting fitness and mental clarity.",
        "desc": "Thoma's voice is confident, warm, and steady, delivered at a moderate pace with clean room acoustics.",
    },
    {
        "name": "kavitha_ta",
        "lang": "ta",
        "voice": "Kavitha",
        "text": "ஆரோக்கியமான வாழ்விற்கு தினமும் உடற்பயிற்சி செய்வது மிகவும் அவசியம்.",
        "desc": "Kavitha's voice is gentle, clear, and bright, delivered at a steady pace in a close-sounding recording with no background noise.",
    },
    {
        "name": "suresh_ta",
        "lang": "ta",
        "voice": "Suresh",
        "text": "இன்றைய உடற்பயிற்சி அமர்வை வெற்றிகரமாக முடித்ததற்கு வாழ்த்துகள்.",
        "desc": "Suresh's voice is calm, resonant, and steady, delivered at a moderate pace in a clean studio room.",
    },
]


def evaluate_and_synthesize(
    model,
    val_loader: DataLoader,
    desc_tokenizer,
    prompt_tokenizer,
    device: torch.device,
    step: int,
    out_dir: str,
    sampling_rate: int = 44100,
    max_val_batches: int = 50,
) -> Tuple[float, Dict[str, str]]:
    """Evaluates validation loss and synthesizes samples for all 4 reference voices."""
    model.eval()
    val_losses = []
    
    print(f"\n--- Running Validation Evaluation at Step {step} ---")
    with torch.no_grad():
        for i, batch in enumerate(val_loader):
            if i >= max_val_batches:
                break
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            prompt_input_ids = batch["prompt_input_ids"].to(device)
            prompt_attention_mask = batch["prompt_attention_mask"].to(device)
            labels = batch["labels"].to(device)

            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                prompt_input_ids=prompt_input_ids,
                prompt_attention_mask=prompt_attention_mask,
                labels=labels,
            )
            val_losses.append(outputs.loss.item())

    mean_val_loss = float(np.mean(val_losses)) if val_losses else 0.0
    print(f"Validation Loss (Step {step}): {mean_val_loss:.4f} (across {len(val_losses)} batches)")

    # Synthesize 4 reference voice samples
    samples_dir = os.path.join(out_dir, "samples", f"step_{step}")
    os.makedirs(samples_dir, exist_ok=True)
    generated_wavs = {}

    print(f"Synthesizing 4 reference voices into {samples_dir} ...")
    with torch.no_grad():
        for s in REFERENCE_SAMPLES:
            d_enc = desc_tokenizer(s["desc"], return_tensors="pt").to(device)
            p_enc = prompt_tokenizer(s["text"], return_tensors="pt").to(device)
            
            gen = model.generate(
                input_ids=d_enc.input_ids,
                attention_mask=d_enc.attention_mask,
                prompt_input_ids=p_enc.input_ids,
                prompt_attention_mask=p_enc.attention_mask,
                do_sample=True,
                temperature=0.9,
                min_new_tokens=10,
            )
            audio = gen.cpu().numpy().squeeze()
            wav_path = os.path.join(samples_dir, f"{s['name']}_step{step}.wav")
            sf.write(wav_path, audio, sampling_rate)
            generated_wavs[s["voice"]] = wav_path
            print(f"  [{s['voice']}] Audio written ({len(audio)/sampling_rate:.2f}s) -> {os.path.basename(wav_path)}")

    model.train()
    return mean_val_loss, generated_wavs


# -----------------------------------------------------------------------------
# Checkpoint Manager (Single In-Place Best Model)
# -----------------------------------------------------------------------------
def print_disk_usage():
    target = '/kaggle/working' if os.path.exists('/kaggle/working') else '.'
    total, used, free = shutil.disk_usage(target)
    print(f" Disk Usage ({target}): Used {used/(1024**3):.2f} GB / Total {total/(1024**3):.2f} GB (Free: {free/(1024**3):.2f} GB)")


class SingleBestCheckpointManager:
    """Manages a single in-place best model checkpoint directory (outputs/best_model)."""
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        self.best_model_dir = os.path.join(output_dir, "best_model")
        self.best_val_loss = float("inf")
        self.best_step = 0
        os.makedirs(self.best_model_dir, exist_ok=True)

    def save_if_best(
        self,
        model,
        desc_tokenizer,
        prompt_tokenizer,
        step: int,
        val_loss: float,
    ) -> None:
        if val_loss < self.best_val_loss:
            prev_best = self.best_val_loss
            self.best_val_loss = val_loss
            self.best_step = step

            temp_dir = os.path.join(self.output_dir, "best_model_temp")
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
            os.makedirs(temp_dir, exist_ok=True)

            # Save model weights and tokenizers only (no massive optimizer dumps)
            model.save_pretrained(temp_dir)
            prompt_tokenizer.save_pretrained(temp_dir)
            desc_tokenizer.save_pretrained(os.path.join(temp_dir, "desc_tokenizer"))
            prompt_tokenizer.save_pretrained(os.path.join(temp_dir, "prompt_tokenizer"))

            with open(os.path.join(temp_dir, "training_metric.json"), "w") as f:
                json.dump({
                    "best_step": step,
                    "best_val_loss": round(val_loss, 4),
                    "prev_val_loss": round(prev_best, 4) if prev_best != float("inf") else None
                }, f, indent=2)

            # Atomically replace best_model
            if os.path.exists(self.best_model_dir):
                shutil.rmtree(self.best_model_dir)
            os.rename(temp_dir, self.best_model_dir)
            print(f" NEW BEST MODEL SAVED IN-PLACE @ Step {step} (Val Loss: {val_loss:.4f} < {prev_best:.4f})")
            print_disk_usage()
        else:
            print(f" Val loss {val_loss:.4f} did not improve upon best {self.best_val_loss:.4f} (Step {self.best_step}). In-place checkpoint preserved.")


# -----------------------------------------------------------------------------
# Main Training Routine
# -----------------------------------------------------------------------------
def train(args):
    print("=" * 80)
    print("      INDIC PARLER-TTS: COMBINED TAMIL + INDIAN ENGLISH FINE-TUNING")
    print("=" * 80)
    
    # Device setup
    assert torch.cuda.is_available(), "CRITICAL: CUDA GPU is required for training!"
    device = torch.device("cuda:0")
    gpu_name = torch.cuda.get_device_name(0)
    vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
    print(f"Active Device        : {gpu_name} ({vram_gb:.2f} GB VRAM)")
    print(f"Precision Mode       : Strict FP32 (torch.float32, use_bfloat16: False)")
    print(f"Gradient Accum Steps : {args.grad_accum_steps}")
    print(f"Batch Size (Per Step): {args.batch_size} (Effective Batch Size: {args.batch_size * args.grad_accum_steps})")
    print(f"Learning Rate        : {args.lr} (Cosine with {args.warmup_ratio*100:.1f}% warmup)")
    print("=" * 80)

    # Load Model & Tokenizers
    print(f"\nLoading base model from '{args.model_id}' ...")
    from parler_tts import ParlerTTSForConditionalGeneration
    
    model = ParlerTTSForConditionalGeneration.from_pretrained(
        args.model_id,
        torch_dtype=torch.float32,
        token=args.hf_token,
    )
    model.to(device)
    model.train()
    model.gradient_checkpointing_enable()

    desc_tokenizer = AutoTokenizer.from_pretrained(
        model.config.text_encoder._name_or_path if hasattr(model.config, "text_encoder") else "google/flan-t5-large",
        token=args.hf_token,
    )
    prompt_tokenizer = AutoTokenizer.from_pretrained(args.model_id, token=args.hf_token)
    sampling_rate = model.config.sampling_rate

    # Tokenizer verification assertions:
    test_tamil_phrase = "வாங்க ஆரம்பிக்கலாம்"
    test_tamil_ids = prompt_tokenizer.encode(test_tamil_phrase, add_special_tokens=False)
    unk_id = prompt_tokenizer.unk_token_id
    num_unk = sum(1 for tid in test_tamil_ids if tid == unk_id)
    assert num_unk == 0, f"FATAL: Tamil text encoded with {num_unk} <unk> tokens in prompt_tokenizer!"
    assert prompt_tokenizer.vocab_size > 80000, f"FATAL: prompt_tokenizer vocab size {prompt_tokenizer.vocab_size} is too small (expected Indic vocab > 80,000)!"
    print(f" Tokenizer verification PASSED: prompt_tokenizer vocab={prompt_tokenizer.vocab_size}, Tamil '{test_tamil_phrase}' -> {len(test_tamil_ids)} tokens (0 <unk>).")

    # Setup Optimizer
    print("\nInitializing Optimizer...")
    try:
        import bitsandbytes as bnb
        optimizer = bnb.optim.AdamW8bit(model.parameters(), lr=args.lr, betas=(0.9, 0.999), eps=1e-8)
        print(" Using bitsandbytes 8-bit AdamW optimizer.")
    except Exception as e:
        print(f" bitsandbytes not available ({e}), using standard PyTorch AdamW (FP32).")
        optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, betas=(0.9, 0.999), eps=1e-8)

    # Setup Datasets & DataLoaders
    train_dataset = PreEncodedParlerDataset(
        manifest_csv=args.train_csv,
        tokens_dir=args.tokens_dir,
        desc_tokenizer=desc_tokenizer,
        prompt_tokenizer=prompt_tokenizer,
    )
    val_dataset = PreEncodedParlerDataset(
        manifest_csv=args.val_csv,
        tokens_dir=args.tokens_dir,
        desc_tokenizer=desc_tokenizer,
        prompt_tokenizer=prompt_tokenizer,
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        shuffle=True,
        collate_fn=collate_fn_batch1,
        num_workers=args.num_workers,
        pin_memory=True,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        collate_fn=collate_fn_batch1,
        num_workers=args.num_workers,
    )

    # Compute Total Steps & Scheduler
    steps_per_epoch = len(train_loader) // args.grad_accum_steps
    total_optimizer_steps = args.epochs * steps_per_epoch
    warmup_steps = int(total_optimizer_steps * args.warmup_ratio)

    print(f"\nTraining Plan:")
    print(f"  - Epochs               : {args.epochs}")
    print(f"  - Samples per Epoch    : {len(train_loader):,}")
    print(f"  - Steps per Epoch      : {steps_per_epoch:,} optimizer steps")
    print(f"  - Total Optimizer Steps: {total_optimizer_steps:,}")
    print(f"  - Warmup Steps         : {warmup_steps:,}")
    print(f"  - Eval / Checkpoint Every: {args.eval_every_steps:,} optimizer steps")

    scheduler = get_cosine_schedule_with_warmup(
        optimizer,
        num_warmup_steps=warmup_steps,
        num_training_steps=total_optimizer_steps,
    )

    # Checkpoint Manager & Output Directories
    os.makedirs(args.output_dir, exist_ok=True)
    checkpoints_dir = os.path.join(args.output_dir, "checkpoints")
    logs_dir = os.path.join(args.output_dir, "train_logs")
    os.makedirs(logs_dir, exist_ok=True)

    ckpt_mgr = SingleBestCheckpointManager(output_dir=args.output_dir)

    # Initial Pre-Training Zero-Shot Validation Check
    print("\nPerforming Pre-Training Baseline Validation & Synthesis...")
    init_val_loss, _ = evaluate_and_synthesize(
        model=model,
        val_loader=val_loader,
        desc_tokenizer=desc_tokenizer,
        prompt_tokenizer=prompt_tokenizer,
        device=device,
        step=0,
        out_dir=args.output_dir,
        sampling_rate=sampling_rate,
        max_val_batches=20,
    )
    print(f"Baseline Validation Loss (Step 0): {init_val_loss:.4f}")
    ckpt_mgr.save_if_best(
        model=model,
        desc_tokenizer=desc_tokenizer,
        prompt_tokenizer=prompt_tokenizer,
        step=0,
        val_loss=init_val_loss,
    )

    # Training Loop
    global_opt_step = 0
    micro_step = 0
    running_loss = 0.0
    history = []
    t_train_start = time.time()
    t_step_start = time.time()

    print("\n" + "=" * 80)
    print("                     COMMENCING TRAINING LOOP")
    print("=" * 80)

    for epoch in range(1, args.epochs + 1):
        print(f"\n>>> Epoch {epoch}/{args.epochs} <<<")
        for batch in train_loader:
            micro_step += 1
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            prompt_input_ids = batch["prompt_input_ids"].to(device)
            prompt_attention_mask = batch["prompt_attention_mask"].to(device)
            labels = batch["labels"].to(device)

            # Forward pass
            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                prompt_input_ids=prompt_input_ids,
                prompt_attention_mask=prompt_attention_mask,
                labels=labels,
            )

            loss = outputs.loss / args.grad_accum_steps
            loss.backward()
            running_loss += loss.item() * args.grad_accum_steps

            # Optimizer Step on Gradient Accumulation Boundary
            if micro_step % args.grad_accum_steps == 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), args.max_grad_norm)
                optimizer.step()
                scheduler.step()
                optimizer.zero_grad()
                global_opt_step += 1

                step_loss = running_loss / args.grad_accum_steps
                running_loss = 0.0
                step_time = time.time() - t_step_start
                t_step_start = time.time()
                curr_lr = scheduler.get_last_lr()[0]
                peak_vram = torch.cuda.max_memory_allocated(device) / (1024**3)

                # Logging
                if global_opt_step % args.log_every_steps == 0 or global_opt_step == 1:
                    print(
                        f"  [Ep {epoch} | Step {global_opt_step:>4d}/{total_optimizer_steps}] "
                        f"Loss: {step_loss:.4f} | LR: {curr_lr:.2e} | "
                        f"Step: {step_time:.2f}s | Peak VRAM: {peak_vram:.2f} GB"
                    )

                history.append({
                    "step": global_opt_step,
                    "epoch": epoch,
                    "train_loss": round(step_loss, 4),
                    "lr": curr_lr,
                    "step_time_s": round(step_time, 2),
                    "peak_vram_gb": round(peak_vram, 2),
                })

                # Evaluation & Checkpointing Interval
                if global_opt_step % args.eval_every_steps == 0:
                    val_loss, _ = evaluate_and_synthesize(
                        model=model,
                        val_loader=val_loader,
                        desc_tokenizer=desc_tokenizer,
                        prompt_tokenizer=prompt_tokenizer,
                        device=device,
                        step=global_opt_step,
                        out_dir=args.output_dir,
                        sampling_rate=sampling_rate,
                    )
                    ckpt_mgr.save_if_best(
                        model=model,
                        desc_tokenizer=desc_tokenizer,
                        prompt_tokenizer=prompt_tokenizer,
                        step=global_opt_step,
                        val_loss=val_loss,
                    )
                    history[-1]["val_loss"] = round(val_loss, 4)

                    # Export intermediate history CSV
                    pd.DataFrame(history).to_csv(os.path.join(logs_dir, "train_history.csv"), index=False)

    # Final Evaluation & Save
    print("\n" + "=" * 80)
    print("TRAINING LOOP COMPLETE - RUNNING FINAL EVALUATION")
    print("=" * 80)
    final_val_loss, _ = evaluate_and_synthesize(
        model=model,
        val_loader=val_loader,
        desc_tokenizer=desc_tokenizer,
        prompt_tokenizer=prompt_tokenizer,
        device=device,
        step=global_opt_step,
        out_dir=args.output_dir,
        sampling_rate=sampling_rate,
    )
    ckpt_mgr.save_if_best(
        model=model,
        desc_tokenizer=desc_tokenizer,
        prompt_tokenizer=prompt_tokenizer,
        step=global_opt_step,
        val_loss=final_val_loss,
    )

    total_training_time = time.time() - t_train_start
    print(f"\nTotal Training Duration: {total_training_time/60:.2f} minutes")
    print(f"Final Validation Loss  : {final_val_loss:.4f}")

    # Export Final Training History
    df_hist = pd.DataFrame(history)
    hist_path = os.path.join(logs_dir, "train_history.csv")
    df_hist.to_csv(hist_path, index=False)
    print(f"Saved complete training metrics to: {hist_path}")

    print("\n PHASE 5 FINE-TUNING EXECUTION COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Indic Parler-TTS Joint Fine-Tuning Pipeline")
    parser.add_argument("--model_id", type=str, default="ai4bharat/indic-parler-tts")
    parser.add_argument("--train_csv", type=str, default="data/processed/train.csv")
    parser.add_argument("--val_csv", type=str, default="data/processed/val.csv")
    parser.add_argument("--tokens_dir", type=str, default="data/processed/dac_tokens")
    parser.add_argument("--output_dir", type=str, default="outputs")
    parser.add_argument("--hf_token", type=str, default=os.environ.get("HF_TOKEN", ""))
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch_size", type=int, default=1)
    parser.add_argument("--grad_accum_steps", type=int, default=8)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--warmup_ratio", type=float, default=0.05)
    parser.add_argument("--max_grad_norm", type=float, default=1.0)
    parser.add_argument("--log_every_steps", type=int, default=10)
    parser.add_argument("--eval_every_steps", type=int, default=250)
    parser.add_argument("--num_workers", type=int, default=2)
    args = parser.parse_args()

    train(args)

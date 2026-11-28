import os, sys, time, hashlib, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import soundfile as sf
import torch
from transformers import AutoTokenizer
from parler_tts import ParlerTTSForConditionalGeneration
from app.text_norm import normalize_text, chunk_text
from app.voices import voice_manager

# Set high CPU performance
num_threads = min(os.cpu_count() or 4, 6)
torch.set_num_threads(num_threads)
os.environ["MKL_NUM_THREADS"] = str(num_threads)
os.environ["OMP_NUM_THREADS"] = str(num_threads)

model_path = os.environ.get("MODEL_PATH", "outputs/best_model")
cache_dir = os.environ.get("TTS_CACHE_DIR", "outputs/tts_cache")
os.makedirs(cache_dir, exist_ok=True)

device = torch.device("cpu")
print(f"[Pre-warm] Initializing model from {model_path} on {device} (threads={num_threads})...")

desc_tok_path = "outputs/desc_tokenizer" if os.path.exists("outputs/desc_tokenizer") else "google/flan-t5-large"
indic_tok_path = "outputs/indic_tokenizer" if os.path.exists("outputs/indic_tokenizer") else "ai4bharat/indic-parler-tts"
desc_tokenizer = AutoTokenizer.from_pretrained(desc_tok_path)
prompt_tokenizer = AutoTokenizer.from_pretrained(indic_tok_path)

model = ParlerTTSForConditionalGeneration.from_pretrained(
    model_path,
    torch_dtype=torch.bfloat16,
    use_safetensors=False,
    low_cpu_mem_usage=True,
)
model.to(device)
model.eval()
sampling_rate = getattr(model.config, "sampling_rate", 44100)
print(f"[Pre-warm] Model ready! Sampling rate: {sampling_rate} Hz")


def synthesize_and_cache(voice_id: str, raw_text: str, speed: float = 1.0):
    vp = voice_manager.resolve_voice(voice_id, text=raw_text)
    clean_text = normalize_text(raw_text, lang=vp.lang)

    pipe_key = hashlib.sha256(f"{vp.id}|{clean_text}|{speed:.2f}".encode("utf-8")).hexdigest()
    colon_key = hashlib.sha256(f"{vp.id}:{clean_text}:{speed:.2f}".encode("utf-8")).hexdigest()

    pipe_wav = os.path.join(cache_dir, f"{pipe_key}.wav")
    colon_wav = os.path.join(cache_dir, f"{colon_key}.wav")

    if os.path.exists(pipe_wav) and os.path.exists(colon_wav):
        print(f"  [CACHE ALREADY EXISTS] {vp.id}: '{clean_text[:40]}...'")
        return

    t0 = time.time()
    desc = vp.description
    if speed > 1.15:
        desc += " Delivered at a brisk, energetic pace."
    elif speed < 0.85:
        desc += " Delivered at a slow, deliberate pace."

    d_enc = desc_tokenizer(desc, return_tensors="pt").to(device)

    chunks = chunk_text(clean_text, max_words=24)
    if not chunks:
        chunks = [clean_text]

    audio_segments = []
    silence_padding = np.zeros(int(0.12 * sampling_rate), dtype=np.float32)

    for chunk_idx, chunk in enumerate(chunks):
        p_enc = prompt_tokenizer(chunk, return_tensors="pt").to(device)

        is_tamil = vp.lang == "ta" or any("\u0B80" <= c <= "\u0BFF" for c in chunk)
        frames_per_word = 56 if is_tamil else 32
        min_cap = 220 if is_tamil else 180
        max_cap = 560 if is_tamil else 420
        dyn_max = min(max(len(chunk.split()) * frames_per_word + 140, min_cap), max_cap)

        if vp.seed:
            torch.manual_seed(vp.seed + chunk_idx)

        with torch.no_grad():
            gen = model.generate(
                input_ids=d_enc.input_ids,
                attention_mask=d_enc.attention_mask,
                prompt_input_ids=p_enc.input_ids,
                prompt_attention_mask=p_enc.attention_mask,
                do_sample=True,
                temperature=0.7,
                min_new_tokens=10,
                max_new_tokens=dyn_max,
                pad_token_id=1024,
                eos_token_id=1024,
            )

        seg = gen.to(torch.float32).cpu().numpy().squeeze().astype(np.float32)
        if seg.ndim > 1:
            seg = seg.flatten()
        audio_segments.append(seg)
        if chunk_idx < len(chunks) - 1:
            audio_segments.append(silence_padding)

    full_audio = np.concatenate(audio_segments) if len(audio_segments) > 1 else audio_segments[0]
    max_amp = float(np.max(np.abs(full_audio))) if len(full_audio) > 0 else 0.0
    if max_amp > 1e-5:
        full_audio = (full_audio / max_amp) * 0.95

    dur = round(float(len(full_audio)) / float(sampling_rate), 2)
    meta = {
        "duration_s": dur,
        "voice": vp.id,
        "clean_text": clean_text,
        "speed": speed,
        "timestamp": time.time(),
    }

    # Save to both pipe and colon keys
    for key, path in [(pipe_key, pipe_wav), (colon_key, colon_wav)]:
        sf.write(path, full_audio, sampling_rate, format="WAV", subtype="PCM_16")
        with open(os.path.join(cache_dir, f"{key}.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f)

    elapsed = round(time.time() - t0, 2)
    print(f"  [DONE {elapsed}s | {dur}s audio] {vp.id}: '{clean_text[:50]}...'")


if __name__ == "__main__":
    from app.coach import RESPONSES_EN, RESPONSES_TA

    # Target Batch to synthesize:
    targets = [
        # 1. UI Presets from screenshots
        ("aakash_en", "Sprint in 3, 2, 1! Drive your knees high, pump your arms, and leave everything on the floor!"),
        ("aakash_en", "Keep your tempo up, ten seconds remaining in this high intensity sprint circuit!"),
        ("thoma_en", "Set 3 of barbell squats. Feet shoulder-width apart, brace your core, and push through your heels for 8 solid reps!"),
        ("meera_en", "Bring your heart rate down. Deep breath in through your nose for four counts, hold, and exhale slowly."),
        ("thoma_en", "Bring your heart rate down. Deep breath in through your nose for four counts, hold, and exhale slowly."),
        ("priya_en", "Celebrate every small milestone you reach today on your personal wellness journey."),
        # 2. Key English Q&A (Thoma)
        ("thoma_en", RESPONSES_EN["chest"]),
        ("thoma_en", RESPONSES_EN["bicep"]),
        ("thoma_en", RESPONSES_EN["timings"]),
        ("thoma_en", RESPONSES_EN["location"]),
        ("thoma_en", "Dream Fitness Anna Nagar is located on 2nd Avenue near Roundtana. Visit us today for your free trial!"),
        ("thoma_en", RESPONSES_EN["diet_protein"]),
        ("thoma_en", RESPONSES_EN["fat_loss"]),
        ("thoma_en", RESPONSES_EN["fallback"]),
        ("thoma_en", RESPONSES_EN["tricep"]),
        ("thoma_en", RESPONSES_EN["back"]),
        ("thoma_en", RESPONSES_EN["shoulder"]),
        ("thoma_en", RESPONSES_EN["abs"]),
        ("thoma_en", RESPONSES_EN["legs"]),
        ("thoma_en", RESPONSES_EN["creatine"]),
        ("thoma_en", RESPONSES_EN["bulking"]),
        ("thoma_en", RESPONSES_EN["beginner"]),
        ("thoma_en", RESPONSES_EN["warmup_recovery"]),
        ("thoma_en", RESPONSES_EN["membership"]),
        # 3. Key Tamil Q&A (Kavitha & Suresh)
        ("kavitha_ta", RESPONSES_TA["push_day"]),
        ("kavitha_ta", RESPONSES_TA["pull_day"]),
        ("kavitha_ta", RESPONSES_TA["bicep"]),
        ("kavitha_ta", RESPONSES_TA["tricep"]),
        ("kavitha_ta", RESPONSES_TA["back"]),
        ("kavitha_ta", RESPONSES_TA["shoulder"]),
        ("kavitha_ta", RESPONSES_TA["abs"]),
        ("kavitha_ta", RESPONSES_TA["legs"]),
        ("kavitha_ta", RESPONSES_TA["creatine"]),
        ("kavitha_ta", RESPONSES_TA["bulking"]),
        ("kavitha_ta", RESPONSES_TA["beginner"]),
        ("kavitha_ta", RESPONSES_TA["warmup_recovery"]),
        ("kavitha_ta", RESPONSES_TA["timings"]),
        ("kavitha_ta", RESPONSES_TA["location"]),
        ("kavitha_ta", RESPONSES_TA["membership"]),
        ("kavitha_ta", RESPONSES_TA["fallback"]),
        ("suresh_ta", RESPONSES_TA["bicep"]),
        ("suresh_ta", RESPONSES_TA["tricep"]),
        ("suresh_ta", RESPONSES_TA["back"]),
        ("suresh_ta", RESPONSES_TA["shoulder"]),
        ("suresh_ta", RESPONSES_TA["abs"]),
        ("suresh_ta", RESPONSES_TA["legs"]),
        ("suresh_ta", RESPONSES_TA["diet_protein"]),
        ("suresh_ta", RESPONSES_TA["creatine"]),
        ("suresh_ta", RESPONSES_TA["bulking"]),
        ("suresh_ta", RESPONSES_TA["fat_loss"]),
        ("suresh_ta", RESPONSES_TA["timings"]),
        ("suresh_ta", RESPONSES_TA["location"]),
        ("suresh_ta", RESPONSES_TA["membership"]),
    ]

    print(f"\n[Pre-warm] Starting batch synthesis of {len(targets)} targets...")
    for idx, (voice, text) in enumerate(targets, 1):
        print(f"\n({idx}/{len(targets)}) Processing {voice}...")
        try:
            synthesize_and_cache(voice, text, speed=1.0)
        except Exception as e:
            print(f"  [ERROR] Failed {voice}: {e}")

    print("\n[Pre-warm] All batch items processed!")

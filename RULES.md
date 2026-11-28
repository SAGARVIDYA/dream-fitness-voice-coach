# Project Execution Rules (EN_TA_TTS_Roadmap_v2_IndicParler)

Strict adherence to these rules is mandatory across all project phases and automation scripts.

---

## 1. Environment & Dependencies
- **Target Runtime**: Python 3.10 (pin exact versions in `requirements.txt`).
- **Dependency Isolation**: All packages must be installed in an isolated environment (`.venv`).
- **Reproducibility**: Explicitly pin all package versions (`transformers`, `parler-tts`, `soundfile`, `torch`, etc.).
- **Hardware Profile**: Kaggle T4/P100 GPUs do not support `bfloat16` (`bf16`). Always start in **FP32**. Only test `FP16` if explicitly stable. Never use `bf16` on T4/P100 to avoid NaN loss and corrupted audio.

---

## 2. Security & Artifact Constraints
- **Never Commit Tokens**: Hugging Face tokens (`HF_TOKEN`), Kaggle API credentials (`KAGGLE_USERNAME`, `KAGGLE_KEY`), and secret `.env` files must NEVER be committed to Git.
- **Never Commit Audio or Checkpoints**: Audio files (`*.wav`, `*.mp3`, `*.flac`) and model checkpoints (`*.pt`, `*.bin`, `*.safetensors`) must NEVER enter Git. A pre-commit hook enforces a strict 5 MB file size limit.
- **Inference Mode**: GPU-only inference in deployment. Fail fast at startup if CUDA is unavailable.

---

## 3. Data Governance & Speaker Limits
- **Licensing First**: Check and record every model and dataset license in `docs/data_sources.md` before commercial or research usage.
- **Speaker Distribution**: Raw data sampling must be spread across many speakers. No single speaker may represent more than 10–15% of any language dataset.
- **Split Strategy**: Always split by **speaker**, never by clip. Test and validation speakers must remain strictly unseen during training.
- **Audio Cleanliness**: Single-speaker segments only; reject overlapping speech, background music, and laughter. Retain ~0.2s padding at edges.

---

## 4. Execution & Logging
- **Logging**: Log every run, execution time, GPU memory footprint, and metrics to structured log files and CSV manifests.
- **Three Go/No-Go Gates (Phase 3 Pilot)**:
  1. *Gate 1 (Inference)*: Pretrained Indic Parler-TTS must clearly synthesize 10 Tamil and 10 English sentences within memory limits.
  2. *Gate 2 (Memory)*: Single fine-tune step on 200 clips (batch 1, gradient checkpointing, FP32) must run on Kaggle GPU without OOM.
  3. *Gate 3 (Learning)*: 200-clip pilot run must demonstrate declining loss without sample degradation before scaling to full training.
- **User Gate Approvals**: Never download full raw audio archives or run full dataset training without explicit user review and approval.

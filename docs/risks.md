# Risk Management & Troubleshooting Guide

This document captures potential operational risks, error symptoms, and pre-planned engineering fixes across the lifecycle of the English + Tamil Indic Parler-TTS project (derived from Section 7 of the technical roadmap).

---

## Risk Matrix

| Risk Domain | Risk Level | Error Symptom | Root Cause | Engineering Fix / Mitigation |
| :--- | :---: | :--- | :--- | :--- |
| **GPU Memory** | **High** | `CUDA out of memory` | Model size / large batch / long audio clips | Use **Mini model**, batch size = 1 with gradient accumulation + gradient checkpointing, 8-bit AdamW optimizer (`bitsandbytes`), cap clips strictly under 10–12 s. |
| **No bf16 on T4/P100** | **High** | `NaN loss`, silent / garbled audio | Kaggle T4 & P100 lack native hardware `bf16` compute | Start strictly in **FP32**. Only test `FP16` after loss convergence is confirmed stable. Never enable `bf16`. |
| **Speaker Descriptions** | **High** | Tagging tool dependency failure, slow inference, hallucinated attributes | Unstable automatic audio captioners (e.g. DataSpeech) | Use deterministic **template-based descriptions** per speaker (e.g., gender, tone, tempo, clean acoustics) with speaker-level consistency. |
| **Sample Rate / Codec Mismatch** | **Resolved** | Shape mismatch, pitch distortion, tensor shape errors | Audio sampling rate does not match codec expectations | **VERIFIED (Phase 2A Gate)**: `ai4bharat/indic-parler-tts` uses `ylacombe/dac_44khz` (DacFeatureExtractor / DacModel) requiring **exactly 44,100 Hz (44.1 kHz)** mono audio. Resampling all Phase 2 audio to 44.1 kHz. |
| **Package Version Conflicts** | **Medium** | `ImportError`, symbol missing in `transformers` / `parler-tts` | Fast-moving upstream Parler-TTS codebase | Pin exact commit/release versions of `transformers`, `parler-tts`, `accelerate`, and `torch` in `requirements.txt`. |
| **Small-Data Overfitting** | **Medium** | Validation loss increases; synthesized speech sounds robotic | Disproportionate parameter-to-data ratio | Employ low learning rate ($10^{-5}$ to $5 \times 10^{-5}$), cosine decay, early stopping, and save checkpoints evaluated on holdout validation loss. |
| **Kaggle Session Timeouts** | **Medium** | Training progress lost due to 12h/session cutoff | Session termination on idle or limit hit | Implement automated periodic checkpointing (every 200–500 steps) with direct upload to a private Hugging Face Model Hub repository. |
| **Tamil Text Normalization** | **Medium** | Digits, English borrowings, or acronyms mispronounced or skipped | Unexpanded numerals, mixed orthography | Enforce Unicode NFC normalization, explicit Tamil number expansion, and phonetic transliteration/expansion in preprocessing. |
| **Inference Quirks** | **Medium** | Audio cut-offs, repetitions, hallucinated babble | Unbounded text length, high temperature, decoding loop | Implement punctuation-aware sentence chunking, cap text to 300 characters per call, and tune repetition penalties. |
| **API Latency / Throughput** | **Medium** | Real-time factor (RTF) > 1.0 (slower than real-time playback) | First-run CUDA compilation overhead, unbatched calls | Run warm-up inferences at startup, use `torch.inference_mode()`, and benchmark on target deployment GPU. |
| **Licensing Liability** | **Low-Med** | Inability to use commercially or publish weights | Restrictive non-commercial licenses in corpora | Maintain strict attribution to CC BY 4.0 and Apache 2.0 sources in `docs/data_sources.md`. |

---

## Verified Codec & Architecture Specifications (`ai4bharat/indic-parler-tts`)
- **Audio Codec**: Descript Audio Codec (`ylacombe/dac_44khz`, `DacModel` / `DacFeatureExtractor`)
- **Sampling Rate**: `44,100 Hz` (44.1 kHz uniform)
- **Hop Length**: `512`
- **Channels**: `1` (Mono)
- **Architecture**: `parler_tts` (`vocab_size: 90,714`)
- **Target Precision**: `torch_dtype: float32`, `use_bfloat16: False` (Strict FP32 compute on Kaggle T4/P100)
- **Verification Timestamp**: 2026-11-20 (Phase 2A Gate Pre-flight)


# Dataset & Model Licences and Sources

This document tracks all data sources, models, licenses, and terms of use for the English + Tamil Indic Parler-TTS pipeline.

---

## 1. Models

### Indic Parler-TTS (Mini)
- **Identifier**: `ai4bharat/indic-parler-tts`
- **Origin**: AI4Bharat, IIT Madras
- **Architecture**: Parler-TTS Mini (Transformer-based audio decoder conditioned on text descriptions and phonemes/transcripts)
- **License**: **Apache 2.0** (Permissive; commercial and non-commercial use permitted with attribution)
- **Languages**: Indic languages (including Tamil) and English
- **Audio Output Codec**: DAC / EnCodec (specified in model card; typically 24 kHz or 44.1 kHz)

---

## 2. Speech Datasets

### A. Tamil: SPRING-INX Corpus
- **Dataset Repository**: `SPRINGLab/SPRING_INX_Tamil_R2` / `SPRINGLab/SPRING_INX_Tamil_R1`
- **Origin**: SPRING Lab, Indian Institute of Technology (IIT) Madras
- **Total Duration**: ~374 hours raw across R1 (~226h) and R2 (~148h)
- **License**: **Creative Commons Attribution 4.0 International (CC BY 4.0)**
- **Commercial Use**: Allowed with appropriate credit, link to license, and indication of modifications.
- **Sampling Strategy**:
  - Target raw pull: ~9,000 clips
  - Speaker constraint: Spread across multiple speakers; no individual speaker may account for more than 10–15% of the total clips.
  - Filtering target: ~3,650 clean clips (3,400 train, 150 val, 100 test).
- **Split Rule**: Partition by speaker ID to prevent speaker leakage between train, validation, and test splits.

### B. English: SPICOR TTS_1.0 Corpus (Indian English)
- **Origin**: SPIRE Lab, Electrical Engineering Dept., Indian Institute of Science (IISc) Bangalore
- **Description**: Natural Indian English phonetically balanced TTS corpus designed for speech synthesis.
- **License**: **Creative Commons Attribution 4.0 International (CC BY 4.0)**
- **Commercial Use**: Allowed with proper attribution to SPIRE Lab, IISc Bangalore.
- **Sampling Strategy**:
  - Target raw pull: ~3,000–4,000 clips
  - Target clean clips: ~1,500–2,250 clips (1,400–2,100 train, 100 val, 50 test)
  - Balanced across male and female speakers.

---

## 3. License Compliance & Attribution Summary

| Asset | Source / Organization | License | Commercial OK? | Attribution Required? |
| :--- | :--- | :--- | :---: | :---: |
| Indic Parler-TTS | AI4Bharat / IIT Madras | Apache 2.0 | Yes | Yes |
| SPRING-INX Tamil | SPRING Lab / IIT Madras | CC BY 4.0 | Yes | Yes |
| SPICOR TTS_1.0 | SPIRE Lab / IISc Bangalore | CC BY 4.0 | Yes | Yes |

*All datasets and base model checkpoints selected for this project allow commercialization under permissive terms, subject to including proper attribution in documentation, API notices, and distribution packages.*

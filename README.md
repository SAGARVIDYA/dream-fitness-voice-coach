---
title: Dream Fitness Voice Coach
emoji: 🏋️
colorFrom: red
colorTo: gray
sdk: gradio
sdk_version: 5.9.1
app_file: app.py
app_port: 7860
pinned: false
---

# Dream Fitness Anna Nagar — Bilingual AI Voice Coach & Speech Studio

Production-grade bilingual Text-to-Speech (TTS) and interactive fitness coaching system powered by **Indic Parler-TTS (44.1 kHz)**. Features 10 curated voice personas (Tamil and Indian English), OpenAI-compatible API serving, real-time waveform visualizers, instant SHA-256 disk caching, and browser Web Speech API voice input.

---

## 1. Key Features

- **10 Curated Coach Personas**:
  - **Tamil (`*_ta`)**: Kavitha (Chief Head Coach), Suresh (Strength & Hypertrophy), Selvi (Mobility & Yoga), Murugan (Old-School Powerlifting), Anitha (HIIT Conditioning).
  - **Indian English (`*_en`)**: Thoma (Master Strength Coach), Mary (Routine & Form Guide), Aakash (HIIT & Sprint Coach), Meera (Breathwork & Recovery), Priya (Cardio & Wellness).
- **Interactive Web Studio (`GET /`)**:
  - 3D perspective tilt cards, live crimson audio waveform visualizer, and particle canvas.
  - **Browser Web Speech API (`🎙️ Speak Question`)**: Live speech-to-text mic input that auto-selects `ta-IN` for Tamil coaches and `en-IN` for English coaches, auto-submitting recognized voice queries directly to the coach.
  - **Simultaneous Audio & Text Delivery**: Answer text and audio playback trigger synchronously with zero lag.
- **Smart Fitness Q&A Engine (`POST /v1/coach/ask`)**:
  - Answers gym queries across Tamil, English, and Tanglish (workout splits, PPL routines, diet/protein, bulking, fat loss, location, and timings).
  - Strict single-sentence format (10–14 words) enabling ultra-fast single-pass TTS synthesis.
- **High-Performance Audio Engine (`POST /v1/audio/speech`)**:
  - SHA-256 disk caching (`outputs/tts_cache/`) delivering responses in `<20ms` (`X-Cache: HIT`).
  - Isolated multi-threaded worker subprocess with generous token headroom (up to 720 tokens) ensuring zero ending word truncation.

---

## 2. API Endpoints

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/` | `GET` | Interactive 3D Dream Fitness Web Studio UI |
| `/health` | `GET` | Health probe (memory RSS, device, voice count, cache status) |
| `/v1/voices` | `GET` | Voice registry with language filtering (`?lang=en` or `?lang=ta`) |
| `/v1/voices/{id}` | `GET` | Persona metadata and acoustic descriptions |
| `/v1/coach/ask` | `POST` | Bilingual fitness advice intent router |
| `/v1/audio/speech` | `POST` | OpenAI-compatible 44.1 kHz 16-bit PCM WAV speech synthesis |

---

## 3. Quickstart & Local Serving

### Prerequisites
- Python 3.10+
- PyTorch 2.2+ with CPU or CUDA support
- Model checkpoints loaded in `outputs/best_model/` or fetched from Hugging Face (`ai4bharat/indic-parler-tts`)

### Running Locally (1-Click)
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start Uvicorn live server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --timeout-keep-alive 300

# 3. Open in browser
# Navigate to http://127.0.0.1:8000/
```

### Running with Docker
```bash
# Build and run locally on port 7860
docker build -t dream-fitness-voice-coach .
docker run -p 7860:7860 dream-fitness-voice-coach
```

### Cloud Deployment (Render / Railway / Hugging Face Spaces)

#### 1. Hugging Face Spaces (Docker Space)
- Create a new **Space** on Hugging Face and choose **Docker** as the SDK.
- Push this repository to your Space. The root `Dockerfile` automatically exposes port `7860` and sets up the non-root `appuser` (UID 1000) required by Hugging Face.
- (Optional) Set the `MODEL_PATH` Space secret / variable to point to any custom fine-tuned Hugging Face checkpoint (defaults to `ai4bharat/indic-parler-tts` if `outputs/best_model` is not committed).

#### 2. Render
- Connect your GitHub repository to [Render](https://render.com).
- Click **New Blueprint Instance** and select this repo — Render will automatically read [`render.yaml`](render.yaml).
- Alternatively, deploy as a **Web Service** with:
  - **Build Command**: `pip install --upgrade pip && pip install -r requirements.txt`
  - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --timeout-keep-alive 300`
  - **Environment Variables**: `MODEL_PATH=ai4bharat/indic-parler-tts`, `LAZY_LOAD=1`

#### 3. Railway
- Create a new project on [Railway](https://railway.app) from your GitHub repository.
- Railway detects the root `Dockerfile` automatically, binds `${PORT}`, and launches the service.

#### External Model Configuration
If your fine-tuned model checkpoint is hosted on Hugging Face Hub or an external cloud volume, set:
```bash
export MODEL_PATH="your-hf-username/your-parler-tts-model"
# or
export MODEL_DIR="/mnt/volume/best_model"
```
The application checks `MODEL_PATH` and `MODEL_DIR` first, falling back to local `outputs/best_model/`, and automatically pulling from `ai4bharat/indic-parler-tts` if no local checkpoint directory is present.

### Running Tests
```bash
python -m unittest discover tests
```

---

## 4. Repository Structure

```
├── app/                  # FastAPI inference application & voices
│   ├── coach.py          # Bilingual Q&A router & knowledge base
│   ├── engine.py         # Persistent Parler-TTS engine & SHA-256 caching
│   ├── main.py           # FastAPI endpoints & OpenAI-compatible API
│   ├── synth_worker.py   # Isolated multi-threaded TTS synthesis worker
│   ├── text_norm.py      # Tamil & English numeral expansion & chunking
│   ├── voices.py         # Voice persona manager
│   ├── static/           # Interactive 3D Web Studio UI (index.html)
│   └── voices/           # Voice definitions (voices.json)
├── docker/               # Production Dockerfile & container assets
├── docs/                 # Documentation, data source licenses, risk register
├── eval/                 # Evaluation scripts, CER/WER, similarity metrics
├── notebooks/            # Experimentation & pilot notebooks
├── scripts/              # Data downloading, preprocessing, codec encoding
├── tests/                # Unit test suite (test_api.py, test_voices.py)
├── Makefile              # Automation entry points
├── README.md             # Project documentation
└── requirements.txt      # Production dependencies
```

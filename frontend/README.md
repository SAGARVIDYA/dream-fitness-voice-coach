# 🏋️ Dream Fitness Anna Nagar — AI Voice Coach (Web App)

A production-grade, responsive React + Vite + Tailwind CSS web application for **Dream Fitness Anna Nagar**, powered by **Indic Parler-TTS (44.1 kHz)** running on Hugging Face Spaces (ZeroGPU).

---

## ✨ Features

- **WhatsApp / ChatGPT Style Interactive Chat**:
  - Dark gold gym aesthetic (deep charcoal `#0B0E14`, warm amber `#F59E0B`, crisp slate typography).
  - Multi-turn conversation history persisted across sessions in `localStorage`.
  - Quick-starter prompt chips in English, தமிழ், and Tanglish.
- **10 Curated Bilingual Coaches**:
  - 5 Tamil Coaches (`கவிதா`, `சுரேஷ்`, `செல்வி`, `முருகன்`, `அனிதா`).
  - 5 Indian English Coaches (`Mary`, `Aakash`, `Thoma`, `Priya`, `Meera`).
  - Filterable by language and specialty (HIIT, Strength, Nutrition, Rehab, Yoga).
- **Per-User Daily Quota System (`src/utils/quota.js`)**:
  - **10 Free Voice Replies per day** tracked in `localStorage` keyed by local calendar date (`YYYY-MM-DD`).
  - Automatic midnight rollover check (every 5 seconds and on every send).
  - Prominent Quota Pill with live progress bar and midnight countdown (`Resets in Xh Ym`).
  - Automatic fallback to **Unlimited Free Text Mode** when voice credits are exhausted.
  - ZeroGPU cooling detection: automatically falls back to instant local knowledge base without breaking the chat UI.
- **Custom Waveform Audio Player**:
  - Play/Pause with animated soundwave bars.
  - Interactive timeline scrubber and duration display.
  - Dynamic playback speed selector (`0.75x`, `1.0x`, `1.25x`).
  - Instant `.wav` download button.
  - Free cached audio replay.
- **Direct Hugging Face Space Integration (`src/services/hfApi.js`)**:
  - Connects to `https://veeheeh-dream-fitness-voice-coach.hf.space` via Gradio 5 SSE protocol.
  - Built-in instant fallback knowledge base for Anna Nagar gym timings (5:30 AM – 10:30 PM), location (2nd Avenue, near Roundtana), membership plans (from ₹2,499/mo), and PPL workouts.

---

## 🚀 Getting Started

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Configure Environment
Create or edit `.env`:
```env
VITE_HF_SPACE_URL=https://veeheeh-dream-fitness-voice-coach.hf.space
```

### 3. Run Development Server
```bash
npm run dev
```
Open `http://localhost:3000` in your browser.

### 4. Build for Production
```bash
npm run build
```
Generates an optimized production bundle in `dist/`.

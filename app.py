"""
app.py - Standalone Gradio Web Application for Hugging Face Spaces (ZeroGPU)

Powered by Indic Parler-TTS (44.1 kHz).
Provides interactive voice coach Q&A and bilingual text-to-speech synthesis
across 10 curated Indian English and Tamil personas.
"""

import base64
import os
os.environ["USE_TF"] = "0"
os.environ["USE_JAX"] = "0"
os.environ["USE_TORCH"] = "1"
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")

import re
import tempfile
import gradio as gr
import gradio_client.utils as _gc_utils

# Monkeypatch gradio_client.utils.get_type to handle boolean schemas (e.g. additionalProperties: true)
_orig_get_type = _gc_utils.get_type


def _patched_get_type(schema):
    if isinstance(schema, bool):
        return "Any"
    return _orig_get_type(schema)


_gc_utils.get_type = _patched_get_type

# Hugging Face ZeroGPU decorator with local fallback (duration=30s to conserve quota)
try:
    import spaces
    gpu_decorator = spaces.GPU(duration=30)
except (ImportError, AttributeError):
    def gpu_decorator(fn):
        return fn

from app.coach import get_coach_response
from app.services.tts import tts_service
from app.services.voices import voice_manager

# Ensure cache directory exists
CACHE_DIR = os.environ.get("TTS_CACHE_DIR", "outputs/tts_cache")
os.makedirs(CACHE_DIR, exist_ok=True)

# Voice profiles list
VOICE_IDS = [v.id for v in voice_manager.list_voices()]
DEFAULT_VOICE = "mary_en"


@gpu_decorator
def generate_speech(text: str, voice_id: str, speed: float = 1.0):
    """Synthesizes speech from text using the selected voice persona."""
    if not text or not text.strip():
        return None, "Please provide text to synthesize.", ""

    clean_text = re.sub(r"^\[.*?\]:\s*", "", text).strip()
    if not clean_text:
        return None, "Please provide text to synthesize.", ""

    try:
        wav_bytes, duration_s, rtf, is_cached = tts_service.synthesize(
            text=clean_text,
            voice_id=voice_id,
            speed=float(speed),
            normalize=True,
        )
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav", dir=CACHE_DIR) as tmp:
            tmp.write(wav_bytes)
            tmp_path = tmp.name

        b64_audio = f"data:audio/wav;base64,{base64.b64encode(wav_bytes).decode('ascii')}"
        status_msg = f"Generated {duration_s:.1f}s audio (RTF: {rtf:.2f}x, Cache: {'HIT' if is_cached else 'MISS'})"
        return tmp_path, status_msg, b64_audio
    except Exception as e:
        return None, f"Synthesis error: {str(e)}", ""


@gpu_decorator
def ask_coach_and_speak(question: str, voice_id: str, speed: float = 1.0):
    """Answers a fitness question and synthesizes the response in the coach's voice."""
    if not question or not question.strip():
        return "Please ask a question for the coach.", None, "Please enter a question.", ""

    # Look up coach profile to obtain language, name, and role
    vp = voice_manager.get_voice(voice_id) or voice_manager.resolve_voice(voice_id)
    lang = vp.lang if vp else ("ta" if "ta" in str(voice_id).lower() else "en")
    coach_name = vp.name if vp else str(voice_id).split("_")[0].capitalize()
    role = vp.role if vp else "Coach"

    # 1. Generate smart contextual coach response FIRST
    try:
        raw_answer = get_coach_response(
            question=question.strip(),
            voice_id=voice_id,
            lang=lang,
            coach_name=coach_name,
        )
    except Exception as e_coach:
        print(f"[ask_coach_and_speak] Coach generation notice: {e_coach}")
        raw_answer = "Starter gym plans begin at two thousand four hundred ninety-nine rupees monthly with personal guidance at Anna Nagar!"

    if not raw_answer:
        raw_answer = "Starter gym plans begin at two thousand four hundred ninety-nine rupees monthly with personal guidance at Anna Nagar!"

    # Strip any [Coach Name]: prefix header before passing spoken text to TTS
    spoken_text = re.sub(r"^\[.*?\]:\s*", "", raw_answer).strip()
    display_text = f"[{coach_name} — {role}]: {spoken_text}"

    # 2. Synthesize speech in coach's voice
    try:
        wav_bytes, duration_s, rtf, is_cached = tts_service.synthesize(
            text=spoken_text,
            voice_id=voice_id,
            speed=float(speed),
            normalize=True,
        )
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav", dir=CACHE_DIR) as tmp:
            tmp.write(wav_bytes)
            tmp_path = tmp.name

        b64_audio = f"data:audio/wav;base64,{base64.b64encode(wav_bytes).decode('ascii')}"
        status_msg = f"Synthesized in {duration_s:.1f}s (Cache: {'HIT' if is_cached else 'MISS'})"
        return display_text, tmp_path, status_msg, b64_audio
    except Exception as e_tts:
        import traceback
        traceback.print_exc()
        err_msg = f"Synthesis error: {str(e_tts)}"
        print(f"[ask_coach_and_speak] {err_msg}")
        return display_text, None, err_msg, ""


# Build Standalone Gradio UI
with gr.Blocks(title="Dream Fitness Voice Coach") as demo:
    gr.Markdown("# 🏋️ Dream Fitness Anna Nagar — AI Voice Coach")
    gr.Markdown(
        "Interactive bilingual AI fitness coaching and text-to-speech studio powered by **Indic Parler-TTS (44.1 kHz)**. "
        "Select from 10 curated Tamil and Indian English coaches to ask workout splits, diet advice, or generate natural speech."
    )

    with gr.Tabs():
        with gr.TabItem("💬 Ask Coach (Q&A)"):
            with gr.Row():
                with gr.Column(scale=2):
                    qa_input = gr.Textbox(
                        label="Your Question (Tamil, English, or Tanglish)",
                        placeholder="e.g. today workout, biceps tip, protein diet, timing, fees...",
                        lines=3,
                    )
                    with gr.Row():
                        qa_voice = gr.Dropdown(
                            choices=VOICE_IDS,
                            value=DEFAULT_VOICE,
                            label="Select Coach Persona",
                        )
                        qa_speed = gr.Slider(
                            minimum=0.7,
                            maximum=1.4,
                            value=1.0,
                            step=0.05,
                            label="Cadence / Speed",
                        )
                    qa_btn = gr.Button("Ask Coach & Speak", variant="primary")

                with gr.Column(scale=2):
                    qa_output_text = gr.Textbox(
                        label="Coach Response",
                        lines=3,
                        interactive=False,
                    )
                    qa_output_audio = gr.Audio(
                        label="Spoken Answer",
                        type="filepath",
                        autoplay=True,
                    )
                    qa_status = gr.Markdown("")
                    qa_output_b64 = gr.Textbox(visible=False, label="Base64 Audio")

            qa_btn.click(
                fn=ask_coach_and_speak,
                inputs=[qa_input, qa_voice, qa_speed],
                outputs=[qa_output_text, qa_output_audio, qa_status, qa_output_b64],
                api_name="ask_coach",
            )
            qa_input.submit(
                fn=ask_coach_and_speak,
                inputs=[qa_input, qa_voice, qa_speed],
                outputs=[qa_output_text, qa_output_audio, qa_status, qa_output_b64],
                api_name="ask_coach_submit",
            )

        with gr.TabItem("🎙️ Direct TTS Studio"):
            with gr.Row():
                with gr.Column(scale=2):
                    tts_input = gr.Textbox(
                        label="Text to Synthesize",
                        placeholder="Enter English or Tamil text...",
                        lines=3,
                    )
                    with gr.Row():
                        tts_voice = gr.Dropdown(
                            choices=VOICE_IDS,
                            value=DEFAULT_VOICE,
                            label="Select Voice",
                        )
                        tts_speed = gr.Slider(
                            minimum=0.7,
                            maximum=1.4,
                            value=1.0,
                            step=0.05,
                            label="Speed",
                        )
                    tts_btn = gr.Button("Synthesize Audio", variant="primary")

                with gr.Column(scale=2):
                    tts_audio = gr.Audio(
                        label="Generated Audio (44.1 kHz)",
                        type="filepath",
                    )
                    tts_status = gr.Markdown("")
                    tts_b64 = gr.Textbox(visible=False, label="Base64 Audio")

            tts_btn.click(
                fn=generate_speech,
                inputs=[tts_input, tts_voice, tts_speed],
                outputs=[tts_audio, tts_status, tts_b64],
                api_name="synthesize_tts",
            )
            tts_input.submit(
                fn=generate_speech,
                inputs=[tts_input, tts_voice, tts_speed],
                outputs=[tts_audio, tts_status, tts_b64],
                api_name="synthesize_tts_submit",
            )

        with gr.TabItem("👥 Voice Bank"):
            voice_data = [
                [v.id, v.name, v.lang.upper(), v.gender.capitalize(), v.role, v.style]
                for v in voice_manager.list_voices()
            ]
            gr.Dataframe(
                headers=["Voice ID", "Name", "Language", "Gender", "Role", "Style"],
                value=voice_data,
                interactive=False,
            )

# Enable Gradio queue with concurrency limit for Hugging Face ZeroGPU (@spaces.GPU)
demo.queue(default_concurrency_limit=2)

if __name__ == "__main__":
    demo.launch()

"""
app.py - Root Entrypoint for Hugging Face Spaces (Gradio SDK)

Mounts a Gradio interface alongside the full custom FastAPI Dream Fitness
Web Studio UI and OpenAI-compatible API routes.
"""

import os

# Hugging Face Spaces reserves 7861 for its internal proxy/SSR router.
# Enforce port 7860 and prevent any fallback or probe to 7861.
if os.environ.get("PORT") == "7861":
    os.environ["PORT"] = "7860"
os.environ["GRADIO_SERVER_PORT"] = "7860"
os.environ["GRADIO_NUM_PORTS"] = "1"

import gradio as gr
import uvicorn

from app.main import app as fastapi_app
from app.coach import get_coach_response
from app.voices import voice_manager

# Minimal Gradio interface mounted at /gradio
with gr.Blocks(title="Dream Fitness Voice Studio") as demo:
    gr.Markdown("# 🏋️ Dream Fitness Anna Nagar — AI Voice Coach")
    gr.Markdown(
        "Welcome to the bilingual voice coaching studio! "
        "You can access the full interactive 3D Web Studio UI with real-time waveform visualizers and Web Speech voice input at **[/](/)**.\n\n"
        "Use this quick Gradio interface below to ask coach questions or test responses."
    )

    with gr.Tab("💬 Ask Coach (Q&A)"):
        with gr.Row():
            q_input = gr.Textbox(
                label="Ask your question (Tamil, English, or Tanglish)",
                placeholder="e.g. today workout, biceps tip, protein diet...",
                lines=2,
                scale=3,
            )
            coach_select = gr.Dropdown(
                choices=[v.id for v in voice_manager.list_voices()],
                value="mary_en",
                label="Select Coach",
                scale=1,
            )
        ask_btn = gr.Button("Get Coach Advice", variant="primary")
        ans_output = gr.Textbox(label="Coach Answer", lines=2)

        def handle_ask(q, voice):
            if not q or not q.strip():
                return "Please enter a question for the coach."
            res = get_coach_response(q, voice)
            return f"[{res['coach_name']} - {res['role']}]: {res['answer']}"

        ask_btn.click(fn=handle_ask, inputs=[q_input, coach_select], outputs=ans_output)

    with gr.Tab("🔗 Full Studio UI"):
        gr.Markdown(
            "### 👉 [Click here to open the Full 3D Interactive Web UI](/) with live waveform visualizer, particle canvas, and Web Speech voice recognition!"
        )

# Mount Gradio wrapper onto FastAPI at /gradio
# Full custom HTML/CSS/JS UI remains at / and all /v1/* API endpoints remain untouched
app = gr.mount_gradio_app(fastapi_app, demo, path="/gradio", server_port=7860)

# Delete demo so Hugging Face Spaces runner serves the ASGI app directly
# without attempting an unmounted demo.launch() probe on port 7861
del demo

if __name__ == "__main__":
    # Support Hugging Face ZeroGPU broker startup hook if present
    try:
        from spaces import zero as _spaces_zero
        if hasattr(_spaces_zero, "startup"):
            _spaces_zero.startup()
            print("[app] ZeroGPU startup report sent", flush=True)
    except Exception:
        pass

    port = 7860
    uvicorn.run(app, host="0.0.0.0", port=port, timeout_keep_alive=300)

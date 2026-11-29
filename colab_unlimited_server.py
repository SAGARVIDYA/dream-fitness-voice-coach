#!/usr/bin/env python3
"""
=============================================================================
🔥 DREAM FITNESS ANNA NAGAR — UNLIMITED COLAB GPU VOICE SERVER 🔥
=============================================================================
Run this script on Google Colab (Free T4 or Pro A100 GPU) to launch an
unlimited, high-speed Indic Parler-TTS voice synthesis server.

HOW TO RUN IN GOOGLE COLAB (2 Easy Steps):
-------------------------------------------
Step 1: In a new Colab Notebook, set Runtime -> Change runtime type -> T4 GPU.
Step 2: Run this code cell:

    !git clone https://github.com/SAGARVIDYA/dream-fitness-voice-coach.git
    %cd dream-fitness-voice-coach
    !pip install -r requirements.txt gradio pyngrok
    !python colab_unlimited_server.py

Copy the generated public URL (e.g., https://xxxx.gradio.live or Ngrok URL)
and paste it straight into your Vercel web app's ⚙️ Settings Modal!
=============================================================================
"""

import os
import sys

# Block TensorFlow & JAX before any torch/transformers imports
os.environ["USE_TF"] = "0"
os.environ["USE_JAX"] = "0"
os.environ["USE_TORCH"] = "1"
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")

import argparse
import time

BANNER = """
=============================================================================
🏋️  DREAM FITNESS — UNLIMITED GPU VOICE COACH SERVER (COLAB / STANDALONE)
=============================================================================
"""


def check_gpu():
    try:
        import torch
        if torch.cuda.is_available():
            device_name = torch.cuda.get_device_name(0)
            vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
            print(f"✅ GPU DETECTED: {device_name} ({vram_gb:.1f} GB VRAM)")
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.benchmark = True
            return True
        else:
            print("⚠️  NO GPU DETECTED: Running in CPU mode (slower synthesis).")
            print("💡 TIP: In Colab, go to Runtime -> Change runtime type -> Select T4 GPU.")
            return False
    except ImportError:
        print("⚠️  PyTorch not installed. Please run: pip install torch")
        return False


def setup_ngrok(port, token=None):
    auth_token = token or os.getenv("NGROK_AUTHTOKEN") or os.getenv("NGROK_TOKEN")
    if not auth_token:
        return None

    try:
        from pyngrok import ngrok
        ngrok.set_auth_token(auth_token)
        tunnel = ngrok.connect(port, "http")
        public_url = tunnel.public_url
        if public_url.startswith("http://"):
            public_url = public_url.replace("http://", "https://")
        return public_url
    except Exception as e:
        print(f"⚠️  Ngrok tunnel failed: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(description="Dream Fitness Unlimited GPU Server")
    parser.add_argument("--port", type=int, default=7860, help="Port to listen on (default: 7860)")
    parser.add_argument("--ngrok-token", type=str, default=None, help="Optional Ngrok auth token")
    parser.add_argument("--no-share", action="store_true", help="Disable Gradio public share link")
    args = parser.parse_args()

    print(BANNER)
    has_gpu = check_gpu()

    print("\n📦 Loading Indic Parler-TTS Engine and Bilingual Coaches from app.py...")
    try:
        import importlib.util
        app_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
        spec = importlib.util.spec_from_file_location("app_main", app_path)
        app_main = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(app_main)
        demo = getattr(app_main, "demo")
    except Exception as e:
        print(f"❌ Failed to load Gradio demo from app.py: {e}")
        sys.exit(1)

    # Launch Gradio server
    use_share = not args.no_share
    print(f"\n🚀 Starting Gradio server on port {args.port} (Public Share: {use_share})...")

    ngrok_url = setup_ngrok(args.port, args.ngrok_token)

    # Launch demo
    app, local_url, share_url = demo.launch(
        server_name="0.0.0.0",
        server_port=args.port,
        share=use_share,
        inline=False,
        prevent_thread_lock=True,
    )

    active_url = ngrok_url or share_url or local_url

    print("\n" + "=" * 75)
    print("✨ UNLIMITED GPU SERVER IS READY FOR VERCEL FRONTEND! ✨")
    print("=" * 75)
    if ngrok_url:
        print(f"🌐 NGROK PUBLIC URL:    {ngrok_url}")
    if share_url:
        print(f"🌐 GRADIO PUBLIC URL:   {share_url}")
    print(f"🏠 LOCAL URL:           {local_url}")
    print("=" * 75)
    print("👉 HOW TO CONNECT IN VERCEL:")
    print("   1. Copy the public URL above (e.g., https://xxxx.gradio.live or Ngrok)")
    print("   2. Open your Vercel deployment of Dream Fitness Voice Coach")
    print("   3. Click the ⚙️ Settings button in the top-right header")
    print("   4. Paste the URL and click 'Save & Apply'")
    print("   5. Enjoy 100% UNLIMITED high-speed GPU voice responses!")
    print("=" * 75 + "\n")

    # Keep alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n👋 Server shutdown requested. Exiting...")


if __name__ == "__main__":
    main()

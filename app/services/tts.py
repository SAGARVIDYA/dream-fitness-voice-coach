"""
Forwarder for TTS engine service with Protobuf and SentencePiece safety safeguards.
"""
import os

# Prevent sentencepiece_model_pb2 descriptor crash with protobuf >= 5
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")

from app.engine import engine as tts_service, TTSEngine

__all__ = ["tts_service", "TTSEngine"]

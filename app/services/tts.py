"""
Forwarder for TTS engine service.
"""
from app.engine import engine as tts_service, TTSEngine

__all__ = ["tts_service", "TTSEngine"]

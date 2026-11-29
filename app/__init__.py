"""
app package initialization
Exposes the top-level ASGI application for uvicorn and Hugging Face Spaces.
"""

import gradio_client.utils as _gc_utils

# Monkeypatch gradio_client.utils.get_type to handle boolean schemas (e.g. additionalProperties: true)
_orig_get_type = _gc_utils.get_type


def _patched_get_type(schema):
    if isinstance(schema, bool):
        return "Any"
    return _orig_get_type(schema)


_gc_utils.get_type = _patched_get_type

from app.main import app

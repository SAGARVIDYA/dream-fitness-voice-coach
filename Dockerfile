# Production Container for Dream Fitness Bilingual Voice Coach
# Compatible with Hugging Face Spaces, Render, Railway, and Docker
FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LAZY_LOAD=1 \
    PORT=7860

# Install system audio and git dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    libsndfile1 \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set up non-root user for Hugging Face Spaces security requirements
RUN useradd -m -u 1000 appuser
WORKDIR /home/appuser/app

# Install Python dependencies
COPY --chown=appuser:appuser requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application source, entrypoint, and scripts
COPY --chown=appuser:appuser app.py .
COPY --chown=appuser:appuser app/ ./app/
COPY --chown=appuser:appuser scripts/ ./scripts/

# Create cache directory with user permissions
RUN mkdir -p outputs/tts_cache && chown -R appuser:appuser outputs

USER appuser

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:${PORT:-7860}/health || exit 1

CMD sh -c "uvicorn app:app --host 0.0.0.0 --port ${PORT:-7860} --timeout-keep-alive 300"

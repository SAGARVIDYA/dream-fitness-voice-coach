# English + Tamil Indic Parler-TTS Pipeline Makefile
.PHONY: all data preprocess train eval serve docker clean

PYTHON ?= .venv/Scripts/python.exe

all: data

## Phase 1: Download raw candidate audio samples
data:
	$(PYTHON) scripts/download_tamil.py --max-clips 20 --seed 42

## Phase 2: Audio cleaning, VAD, Whisper CER filtering, and speaker splits
preprocess:
	$(PYTHON) scripts/preprocess.py

## Phase 5: Parler-TTS fine-tuning loop
train:
	$(PYTHON) scripts/train_parler.py

## Phase 6: Model evaluation (CER / WER / speaker similarity / RTF)
eval:
	$(PYTHON) eval/run_eval.py

## Phase 7: Local FastAPI development server (GPU required)
serve:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

## Phase 8: Docker image build for GPU deployment
docker:
	docker build -t entta-tts:0.1 -f docker/Dockerfile .

clean:
	rm -rf __pycache__ .pytest_cache

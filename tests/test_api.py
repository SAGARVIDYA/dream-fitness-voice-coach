"""
tests/test_api.py - Test Suite for FastAPI Speech Microservice

Tests:
- / (Root info)
- /health (Readiness & Liveness probe)
- /v1/voices (Full list & language filtering)
- /v1/voices/{voice_id} (Lookup & 404 validation)
- /v1/audio/speech (Input validation, bad voice 400, synthesis streaming)
- Text normalization & chunking unit tests
"""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

# Ensure root workspace is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Set lazy load so test suite initializes instantly without loading full model into memory
os.environ["LAZY_LOAD"] = "1"
from app.main import app
from app.text_norm import chunk_text, normalize_text
from app.voices import voice_manager


class TestSpeechAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_root_endpoint_ui(self):
        resp = self.client.get("/", headers={"accept": "text/html"})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Gym & Fitness", resp.text)
        self.assertIn("Indic Parler-TTS", resp.text)

    def test_root_endpoint_json(self):
        resp = self.client.get("/", headers={"accept": "application/json"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("service", data)
        self.assertEqual(data["version"], "1.0.0")
        self.assertIn("speech_endpoint", data)

    def test_info_endpoint(self):
        resp = self.client.get("/v1/info")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("service", data)
        self.assertEqual(data["version"], "1.0.0")

    def test_health_probe(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["voices_count"], 10)
        self.assertIn("memory_rss_mb", data)
        self.assertIn("device", data)

    def test_list_all_voices(self):
        resp = self.client.get("/v1/voices")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["total"], 10)
        self.assertEqual(len(data["voices"]), 10)

    def test_filter_voices_by_language(self):
        # English
        resp_en = self.client.get("/v1/voices?lang=en")
        self.assertEqual(resp_en.status_code, 200)
        data_en = resp_en.json()
        self.assertEqual(data_en["total"], 5)
        for v in data_en["voices"]:
            self.assertEqual(v["lang"], "en")

        # Tamil
        resp_ta = self.client.get("/v1/voices?lang=ta")
        self.assertEqual(resp_ta.status_code, 200)
        data_ta = resp_ta.json()
        self.assertEqual(data_ta["total"], 5)
        for v in data_ta["voices"]:
            self.assertEqual(v["lang"], "ta")

    def test_get_single_voice_success(self):
        resp = self.client.get("/v1/voices/mary_en")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["id"], "mary_en")
        self.assertEqual(data["name"], "Mary")
        self.assertEqual(data["lang"], "en")
        self.assertEqual(data["gender"], "female")

    def test_get_single_voice_alias_lookup(self):
        # Can look up by name e.g. "kavitha"
        resp = self.client.get("/v1/voices/kavitha")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["id"], "kavitha_ta")

    def test_get_single_voice_not_found(self):
        resp = self.client.get("/v1/voices/nonexistent_voice_999")
        self.assertEqual(resp.status_code, 404)
        self.assertIn("not found", resp.json()["detail"].lower())

    def test_speech_empty_input_validation(self):
        resp = self.client.post("/v1/audio/speech", json={"input": "", "voice": "mary_en"})
        self.assertEqual(resp.status_code, 422)

    def test_speech_invalid_voice_bad_request(self):
        resp = self.client.post(
            "/v1/audio/speech",
            json={"input": "Hello world", "voice": "nonexistent_voice_xyz"},
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("invalid voice", resp.json()["detail"].lower())

    def test_text_normalization_english(self):
        raw = "Do 15 reps with 20 kg weights in your 3rd set."
        norm = normalize_text(raw, lang="en")
        self.assertIn("fifteen", norm)
        self.assertIn("twenty kilograms", norm)
        self.assertIn("third", norm)

    def test_text_normalization_tamil(self):
        raw = "4வது சுற்றில் 30 விநாடிகள் ஓய்வெடுங்கள்."
        norm = normalize_text(raw, lang="ta")
        self.assertIn("நான்காவது", norm)
        self.assertIn("முப்பது", norm)

    def test_sentence_chunking(self):
        long_text = "Step one: warm up for five minutes. Step two: perform ten pushups, then rest for thirty seconds."
        chunks = chunk_text(long_text, max_words=10)
        self.assertGreater(len(chunks), 1)
        for c in chunks:
            self.assertLessEqual(len(c.split()), 10)

    def test_coach_ask_english(self):
        payload = {
            "question": "What is the best way to build chest muscle and arms?",
            "voice": "thoma_en",
            "speed": 1.0,
        }
        resp = self.client.post("/v1/coach/ask", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["voice"], "thoma_en")
        self.assertEqual(data["coach_name"], "Thoma")
        self.assertEqual(data["lang"], "en")
        self.assertGreater(len(data["answer"]), 20)

    def test_coach_ask_tamil(self):
        payload = {
            "question": "உடல் எடையை குறைக்க கார்டியோ எப்படி செய்ய வேண்டும்?",
            "voice": "kavitha_ta",
            "speed": 1.0,
        }
        resp = self.client.post("/v1/coach/ask", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["voice"], "kavitha_ta")
        self.assertEqual(data["coach_name"], "Kavitha")
        self.assertEqual(data["lang"], "ta")
        self.assertGreater(len(data["answer"]), 20)

    def test_coach_ask_validation(self):
        resp = self.client.post("/v1/coach/ask", json={"question": "", "voice": "mary_en"})
        self.assertEqual(resp.status_code, 422)

        resp = self.client.post("/v1/coach/ask", json={"question": "Help me!", "voice": "unknown_voice"})
        self.assertEqual(resp.status_code, 400)

    @patch("app.engine.engine.synthesize_async")
    def test_speech_synthesis_endpoint_mocked(self, mock_synthesize_async):
        # Mock 44.1 kHz WAV header (RIFF...WAVE)
        mock_wav = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xac\x00\x00\x88\x58\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
        mock_synthesize_async.return_value = (mock_wav, 2.50, 1.25, True)

        payload = {
            "model": "indic-parler-tts",
            "input": "Inhale deeply through your nose and exhale completely.",
            "voice": "meera_en",
            "speed": 1.0,
        }
        resp = self.client.post("/v1/audio/speech", json=payload)

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers["content-type"], "audio/wav")
        disp = resp.headers.get("content-disposition", "") or resp.headers.get("Content-Disposition", "")
        self.assertIn("inline", disp)
        self.assertEqual(resp.headers.get("X-Voice-ID", resp.headers.get("x-voice-id")), "meera_en")
        self.assertEqual(resp.content, mock_wav)


if __name__ == "__main__":
    unittest.main()

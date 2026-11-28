"""
tests/test_voices.py - Test suite for app/voices/voices.json
Compatible with both pytest and unittest.
"""

import json
import os
import unittest


class TestVoiceBank(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(os.path.dirname(__file__), "..", "app", "voices", "voices.json")
        self.assertTrue(os.path.exists(self.path), f"Voice bank not found at {self.path}")
        with open(self.path, "r", encoding="utf-8") as f:
            self.voices_data = json.load(f)

    def test_voice_bank_structure(self):
        self.assertIn("version", self.voices_data)
        self.assertIn("voices", self.voices_data)
        self.assertEqual(len(self.voices_data["voices"]), 10)

    def test_language_balance(self):
        en = [v for v in self.voices_data["voices"] if v["lang"] == "en"]
        ta = [v for v in self.voices_data["voices"] if v["lang"] == "ta"]
        self.assertEqual(len(en), 5, "Expected 5 English voices")
        self.assertEqual(len(ta), 5, "Expected 5 Tamil voices")

    def test_voice_fields_integrity(self):
        required_fields = ["id", "name", "lang", "gender", "role", "description", "sample_prompt"]
        ids = set()
        for v in self.voices_data["voices"]:
            for f in required_fields:
                self.assertIn(f, v, f"Missing {f} in voice {v.get('id')}")
                self.assertTrue(v[f], f"Empty field {f} in voice {v.get('id')}")
            self.assertNotIn(v["id"], ids, f"Duplicate ID {v['id']}")
            ids.add(v["id"])


if __name__ == "__main__":
    unittest.main()

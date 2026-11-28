"""
app/voices.py - Curated Voice Bank Management & Resolution

Provides structured access and intelligent resolution for the 10 production voices
defined in app/voices/voices.json (5 Indian English + 5 Tamil).
"""

import json
import os
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class VoiceProfile:
    id: str
    name: str
    lang: str
    gender: str
    role: str
    style: str
    description: str
    seed: int
    sample_prompt: str
    licence: str


class VoiceManager:
    """Singleton manager for curated voice bank profiles."""

    def __init__(self, json_path: Optional[str] = None):
        if json_path is None:
            json_path = os.path.join(os.path.dirname(__file__), "voices", "voices.json")
        self.json_path = json_path
        self._voices: Dict[str, VoiceProfile] = {}
        self._alias_map: Dict[str, str] = {}
        self.load()

    def load(self):
        """Loads voices from voices.json and builds lookup indices."""
        if not os.path.exists(self.json_path):
            raise FileNotFoundError(f"Voice bank file not found at: {self.json_path}")

        with open(self.json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self._voices.clear()
        self._alias_map.clear()

        for item in data.get("voices", []):
            vp = VoiceProfile(
                id=item["id"],
                name=item["name"],
                lang=item["lang"],
                gender=item["gender"],
                role=item["role"],
                style=item["style"],
                description=item["description"],
                seed=item["seed"],
                sample_prompt=item["sample_prompt"],
                licence=item.get("licence", "CC-BY-4.0"),
            )
            self._voices[vp.id] = vp

            # Aliases: canonical ID (e.g. mary_en), lowercase name (e.g. mary)
            self._alias_map[vp.id.lower()] = vp.id
            self._alias_map[vp.name.lower()] = vp.id
            # Also allow e.g. "mary (en)" or "mary-en"
            self._alias_map[f"{vp.name.lower()}_{vp.lang.lower()}"] = vp.id
            self._alias_map[f"{vp.name.lower()}-{vp.lang.lower()}"] = vp.id

    def list_voices(self) -> List[VoiceProfile]:
        """Returns all registered voice profiles."""
        return list(self._voices.values())

    def get_voice(self, voice_id_or_name: str) -> Optional[VoiceProfile]:
        """Looks up a voice by ID or name (case-insensitive)."""
        key = str(voice_id_or_name).strip().lower()
        if key in self._alias_map:
            canonical_id = self._alias_map[key]
            return self._voices.get(canonical_id)
        return None

    def get_default_voice(self, lang: str = "en") -> VoiceProfile:
        """Returns the canonical reference voice for the given language."""
        if lang.lower().startswith("ta"):
            return self._voices["kavitha_ta"]
        return self._voices["mary_en"]

    def resolve_voice(self, voice_query: Optional[str] = None, text: Optional[str] = None) -> VoiceProfile:
        """
        Resolves voice query to a canonical VoiceProfile.
        If query is invalid or omitted, auto-detects language from text and returns default.
        """
        if voice_query:
            vp = self.get_voice(voice_query)
            if vp:
                return vp

        # Detect language from text (check Tamil Unicode block \u0B80-\u0BFF)
        if text and any("\u0B80" <= c <= "\u0BFF" for c in text):
            return self.get_default_voice("ta")

        return self.get_default_voice("en")


# Global Singleton Instance
voice_manager = VoiceManager()

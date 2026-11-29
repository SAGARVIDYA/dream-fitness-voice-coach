"""
app/text_norm.py - Frontend Text Normalizer & Sentence Chunker

Features:
- English numeral and ordinal expansion (via num2words)
- Metric and fitness unit expansions (kg, reps, min, sec, AM/PM)
- Tamil Unicode NFC preservation and numeral-to-Tamil-words mapping
- Intelligent sentence chunker splitting long fitness cues into fluid clauses
"""

import re
import unicodedata
from typing import List

import num2words


# Tamil numeral lookup for common fitness counts
TAMIL_NUMS = {
    0: "பூஜ்ஜியம்",
    1: "ஒன்று",
    2: "இரண்டு",
    3: "மூன்று",
    4: "நான்கு",
    5: "ஐந்து",
    6: "ஆறு",
    7: "ஏழு",
    8: "எட்டு",
    9: "ஒன்பது",
    10: "பத்து",
    11: "பதினொன்று",
    12: "பன்னிரண்டு",
    13: "பதின்மூன்று",
    14: "பதினான்கு",
    15: "பதினைந்து",
    16: "பதினாறு",
    17: "பதினேழு",
    18: "பதினெட்டு",
    19: "பத்தொன்பது",
    20: "இருபது",
    25: "இருபத்தைந்து",
    30: "முப்பது",
    40: "நாற்பது",
    45: "நாற்பத்தைந்து",
    50: "ஐம்பது",
    60: "அறுபது",
    75: "எழுபத்தைந்து",
    90: "தொண்ணூறு",
    100: "நூறு",
}

TAMIL_ORDINALS = {
    1: "முதலாவது",
    2: "இரண்டாவது",
    3: "மூன்றாவது",
    4: "நான்காவது",
    5: "ஐந்தாவது",
    6: "ஆறாவது",
    7: "ஏழாவது",
    8: "எட்டாவது",
    9: "ஒன்பதாவது",
    10: "பத்தாவது",
}

ENGLISH_UNITS = [
    (r"\b(\d+)\s*kg\b", r"\1 kilograms"),
    (r"\b(\d+)\s*km\b", r"\1 kilometers"),
    (r"\b(\d+)\s*lbs\b", r"\1 pounds"),
    (r"\b(\d+)\s*mins?\b", r"\1 minutes"),
    (r"\b(\d+)\s*secs?\b", r"\1 seconds"),
    (r"\b(\d+)\s*reps?\b", r"\1 repetitions"),
    (r"\b(\d+)\s*sets?\b", r"\1 sets"),
    (r"\b(\d{1,2}):(\d{2})\s*(AM|PM|am|pm)\b", r"\1 \2 \3"),
    (r"\bAM\b", "A M"),
    (r"\bPM\b", "P M"),
    (r"\bam\b", "a m"),
    (r"\bpm\b", "p m"),
]


def expand_tamil_number(n: int) -> str:
    """Converts positive integer up to 100 to Tamil words."""
    if n in TAMIL_NUMS:
        return TAMIL_NUMS[n]
    if 21 <= n <= 29:
        return "இருபத்து " + TAMIL_NUMS[n - 20]
    if 31 <= n <= 39:
        return "முப்பத்து " + TAMIL_NUMS[n - 30]
    if 41 <= n <= 49:
        return "நாற்பத்து " + TAMIL_NUMS[n - 40]
    if 51 <= n <= 59:
        return "ஐம்பத்து " + TAMIL_NUMS[n - 50]
    if 61 <= n <= 69:
        return "அறுபத்து " + TAMIL_NUMS[n - 60]
    if 71 <= n <= 79:
        return "எழுபத்து " + TAMIL_NUMS[n - 70]
    if 81 <= n <= 89:
        return "எண்பத்து " + TAMIL_NUMS[n - 80]
    if 91 <= n <= 99:
        return "தொண்ணூற்று " + TAMIL_NUMS[n - 90]
    return str(n)


def normalize_tamil(text: str) -> str:
    """Normalizes Tamil text, expands numbers, and preserves Unicode NFC."""
    text = unicodedata.normalize("NFC", text).strip()

    # Expand Tamil Ordinals (e.g. 4வது, 1வது)
    def replace_tamil_ordinal(m):
        n = int(m.group(1))
        return TAMIL_ORDINALS.get(n, expand_tamil_number(n) + "வது")

    text = re.sub(r"(\d+)வது", replace_tamil_ordinal, text)

    # Expand Tamil Cardinals (digits surrounded by whitespace or punctuation)
    def replace_tamil_number(m):
        n = int(m.group(1))
        return expand_tamil_number(n)

    text = re.sub(r"\b(\d{1,2})\b", replace_tamil_number, text)

    # Clean double spaces
    text = re.sub(r"[ \t]+", " ", text).strip()
    return text


def normalize_english(text: str) -> str:
    """Normalizes English text, expanding digits, ordinals, and fitness units."""
    text = unicodedata.normalize("NFC", text).strip()

    # Expand fitness units first (e.g. 20 kg -> 20 kilograms)
    for pattern, repl in ENGLISH_UNITS:
        text = re.sub(pattern, repl, text, flags=re.IGNORECASE)

    # Expand ordinals (e.g. 1st, 2nd, 3rd, 4th, 15th)
    def replace_ordinal(m):
        num = int(m.group(1))
        try:
            return num2words.num2words(num, to="ordinal")
        except Exception:
            return m.group(0)

    text = re.sub(r"\b(\d+)(st|nd|rd|th)\b", replace_ordinal, text, flags=re.IGNORECASE)

    # Expand cardinals (e.g. 15 -> fifteen)
    def replace_cardinal(m):
        num = int(m.group(0))
        try:
            return num2words.num2words(num)
        except Exception:
            return m.group(0)

    text = re.sub(r"\b\d+\b", replace_cardinal, text)

    # Replace dashes/hyphens with clean spaces for natural cadence
    text = text.replace("-", " ")
    text = re.sub(r"[ \t]+", " ", text).strip()
    return text


def normalize_text(text: str, lang: str = "en") -> str:
    """Unified entry point for text normalization based on language."""
    if not text:
        return ""
    if lang.lower().startswith("ta") or any("\u0B80" <= c <= "\u0BFF" for c in text):
        return normalize_tamil(text)
    return normalize_english(text)


def chunk_text(text: str, max_words: int = 24) -> List[str]:
    """
    Intelligently splits long text into fluid, cohesive sentences (<= max_words).
    Splits strictly on primary sentence punctuation (. ! ? ; \n).
    Does NOT split on intra-sentence commas so Parler-TTS can model natural pauses and prosody.
    Only splits an unusually long sentence if it exceeds max_words (default 24 words).
    """
    text = text.strip()
    if not text:
        return []

    is_tamil = any("\u0B80" <= c <= "\u0BFF" for c in text)
    effective_max = min(max_words, 16) if is_tamil else max_words

    # Split on primary sentence boundaries (. ! ? ; । \n)
    raw_sentences = re.split(r"(?<=[.!?;\n।])\s+", text)
    chunks = []

    for sentence in raw_sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        words = sentence.split()
        if len(words) <= effective_max:
            chunks.append(sentence)
        else:
            # For unusually long run-on sentences (>effective_max words), split on comma or word boundary
            if "," in sentence:
                sub_parts = [p.strip() for p in re.split(r"(?<=[,])\s+", sentence) if p.strip()]
                cur = []
                cur_len = 0
                for part in sub_parts:
                    p_len = len(part.split())
                    if cur_len + p_len <= effective_max:
                        cur.append(part)
                        cur_len += p_len
                    else:
                        if cur:
                            chunks.append(" ".join(cur))
                        cur = [part]
                        cur_len = p_len
                if cur:
                    chunks.append(" ".join(cur))
            else:
                for i in range(0, len(words), effective_max):
                    sub = " ".join(words[i : i + effective_max]).strip()
                    if sub:
                        chunks.append(sub)

    return [c for c in chunks if c]

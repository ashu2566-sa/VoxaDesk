"""Language detection for English / Hindi (incl. romanised Hindi 'Hinglish').

Strategy (fast, no network, well under the 100 ms budget):
  1. Explicit request ("English please", "Hindi mein baat karo") always wins.
  2. Devanagari characters  -> Hindi.
  3. Romanised-Hindi marker words -> Hindi.
  4. Otherwise English; very short utterances return None (keep the current language).
"""
from __future__ import annotations

import re
from typing import Optional

_DEVANAGARI = re.compile(r"[\u0900-\u097F]")
_LETTERS = re.compile(r"[A-Za-z\u0900-\u097F]")
_WORDS = re.compile(r"[a-z']+")

# Common romanised-Hindi words that are not English words.
_HINGLISH_MARKERS = {
    "hai", "hain", "hoon", "hu", "tha", "thi", "ho", "nahi", "nahin", "haan", "han", "ji",
    "mujhe", "mera", "meri", "mere", "main", "mein", "aap", "aapka", "aapke", "aapki", "hum",
    "hamara", "hamare", "kya", "kyun", "kaise", "kab", "kaun", "kahan", "kitna", "kitne",
    "chahiye", "chahta", "chahti", "karna", "karo", "kariye", "kijiye", "batao", "bataiye",
    "baat", "baare", "ke", "ka", "ki", "ko", "se", "par", "bhi", "toh", "to", "abhi", "bahut",
    "accha", "achha", "theek", "thik", "namaste", "namaskar", "shukriya", "dhanyavaad",
    "samajh", "jaanna", "jaankari", "zaroor", "lekin", "aur", "ya", "wala", "wali", "liye",
}

_EXPLICIT_EN = re.compile(
    r"(english (please|mein|me|only)|in english|speak english|switch to english|talk in english|"
    r"अंग्रेज़ी|अंग्रेजी|इंग्लिश)",
    re.IGNORECASE,
)
_EXPLICIT_HI = re.compile(
    r"(hindi (please|mein|me|only)|in hindi|speak hindi|switch to hindi|talk in hindi|"
    r"हिंदी|हिन्दी)",
    re.IGNORECASE,
)


def explicit_language_request(text: str) -> Optional[str]:
    """Return 'en'/'hi' if the user explicitly asks for a language, else None."""
    if not text:
        return None
    wants_en = bool(_EXPLICIT_EN.search(text))
    wants_hi = bool(_EXPLICIT_HI.search(text))
    if wants_en == wants_hi:  # neither, or ambiguous
        return None
    return "en" if wants_en else "hi"


def detect_language(text: str) -> Optional[str]:
    """Detect 'en' or 'hi' from a transcript. Returns None when there is too little signal."""
    if not text or not text.strip():
        return None
    letters = _LETTERS.findall(text)
    if not letters:
        return None
    devanagari = _DEVANAGARI.findall(text)
    if len(devanagari) / len(letters) >= 0.3:
        return "hi"

    words = _WORDS.findall(text.lower())
    if not words:
        return None
    hits = sum(1 for w in words if w in _HINGLISH_MARKERS)
    if hits >= 2 and hits / len(words) >= 0.3:
        return "hi"
    if len(words) < 2:
        return None  # "okay", "yes" etc.: keep current language
    return "en"


def decide_language(text: str, current: str) -> tuple[str, str]:
    """Return (language, reason). reason is 'explicit', 'detected' or 'unchanged'."""
    explicit = explicit_language_request(text)
    if explicit:
        return explicit, "explicit"
    detected = detect_language(text)
    if detected and detected != current:
        return detected, "detected"
    return current, "unchanged"

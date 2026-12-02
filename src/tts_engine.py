"""Text-to-speech factory (Sarvam AI Bulbul: Indian-accented English and Hindi)."""
from __future__ import annotations

import logging

from livekit.plugins import sarvam

from config.settings import LANGUAGES, Settings

logger = logging.getLogger(__name__)


def build_tts(settings: Settings, language: str = "en") -> sarvam.TTS:
    """Build the TTS for a language ('en' -> en-IN, 'hi' -> hi-IN)."""
    return sarvam.TTS(
        target_language_code=LANGUAGES[language]["tts_code"],
        model=settings.tts_model,
        speaker=settings.tts_speaker,
    )


def switch_tts_language(tts: sarvam.TTS, language: str) -> bool:
    """Switch an existing TTS instance to another language in place. Returns success."""
    try:
        tts.update_options(target_language_code=LANGUAGES[language]["tts_code"])
        return True
    except Exception:  # plugin API differs between versions - never crash the call
        logger.exception("Could not switch TTS language to %s", language)
        return False

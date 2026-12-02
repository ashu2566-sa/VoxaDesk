"""Speech-to-text factory (Sarvam AI Saarika: English, Hindi and Hinglish)."""
from __future__ import annotations

from livekit.plugins import sarvam

from config.settings import Settings


def build_stt(settings: Settings) -> sarvam.STT:
    """Build the STT. language='unknown' lets Sarvam auto-detect English vs Hindi per utterance."""
    return sarvam.STT(language=settings.stt_language, model=settings.stt_model)

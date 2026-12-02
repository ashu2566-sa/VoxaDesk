"""Language detection, switching and context preservation tests."""
import json

import pytest

from src.conversation_manager import ConversationManager
from src.language_detector import decide_language, detect_language, explicit_language_request


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Hello, I want to know about your product", "en"),
        ("We get about 500 calls a day", "en"),
        ("नमस्ते, मुझे आपके प्रोडक्ट के बारे में जानना है", "hi"),
        ("Namaste, main aapke product ke baare mein jaanna chahta hoon", "hi"),
        ("mujhe demo chahiye for my clinic", "hi"),
        ("haan theek hai", "hi"),
        ("okay", None),
        ("", None),
    ],
)
def test_detect_language(text, expected):
    assert detect_language(text) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("English please", "en"),
        ("Can we speak in English?", "en"),
        ("english mein baat karo", "en"),
        ("Hindi mein baat karo", "hi"),
        ("kya aap hindi please", "hi"),
        ("हिंदी में बात करें", "hi"),
        ("tell me about your product", None),
    ],
)
def test_explicit_request(text, expected):
    assert explicit_language_request(text) == expected


def test_decide_language_explicit_beats_detection():
    # Hinglish markers would say 'hi', but the user explicitly asked for English
    assert decide_language("english mein baat karo", "hi") == ("en", "explicit")


def test_short_utterance_keeps_current_language():
    assert decide_language("okay", "hi") == ("hi", "unchanged")


def test_context_preserved_across_switches(tmp_path):
    convo = ConversationManager("presale", tmp_path)
    convo.log_turn("user", "Hi, we get 500 calls a day at our clinic")
    convo.switch_language("hi", "detected")
    convo.log_turn("user", "haan, mujhe demo chahiye")
    convo.switch_language("en", "explicit")
    convo.log_turn("user", "English please, we use Google Calendar")

    ctx = convo.ctx
    assert ctx.language_history == ["en", "hi", "en"]
    assert len(ctx.conversation_history) == 3          # nothing lost on switch
    assert ctx.entities_extracted["daily_volume"] == 500
    assert ctx.entities_extracted["industry"] == "clinic"
    assert ctx.entities_extracted["calendar_system"] == "google calendar"

    summary = convo.finalize()
    assert summary["language_switch_count"] == 2
    assert "demo_request" in summary["topic_categories"]


def test_audit_log_and_summary_written(tmp_path):
    convo = ConversationManager("presale", tmp_path)
    convo.log_turn("user", "hello there")
    convo.log_turn("assistant", "Hello! How can I help?")
    convo.record_latency(1800)
    convo.record_latency(2600)
    summary = convo.finalize()

    lines = convo.turn_log.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert {"timestamp", "role", "language", "content"} <= first.keys()
    assert summary["latency"]["samples"] == 2
    assert convo.summary_file.exists()

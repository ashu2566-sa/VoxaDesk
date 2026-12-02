"""Conversation state, audit logging and analytics.

Writes, per call:
  logs/<timestamp>_<id>.jsonl         one JSON line per turn (timestamped audit trail)
  logs/<timestamp>_<id>.summary.json  analytics summary written when the call ends
"""
from __future__ import annotations

import json
import logging
import re
import statistics
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from src.persistence import append_jsonl

logger = logging.getLogger(__name__)

TOPIC_KEYWORDS: dict[str, tuple[str, ...]] = {
    "appointment_scheduling": ("appointment", "booking", "book", "schedule", "reschedul", "अपॉइंटमेंट", "बुकिंग"),
    "call_volume": ("calls a day", "calls per day", "call volume", "calls daily", "कॉल"),
    "integrations": ("calendar", "outlook", "crm", "integrate", "integration"),
    "languages": ("hindi", "english", "language", "भाषा", "हिंदी"),
    "demo_request": ("demo", "meeting", "trial", "डेमो", "मीटिंग"),
    "product_info": ("product", "feature", "how does", "what does", "प्रोडक्ट"),
    "pricing_request": ("price", "pricing", "cost", "discount", "कीमत", "छूट"),
    "competitor": ("competitor", "compare", "versus"),
    "contract_legal": ("contract", "legal", "agreement"),
}
_POSITIVE = {"great", "good", "excellent", "perfect", "thanks", "thank", "nice", "awesome", "interested",
             "accha", "badhiya", "shukriya", "dhanyavaad", "बढ़िया", "अच्छा", "धन्यवाद"}
_NEGATIVE = {"bad", "terrible", "worst", "angry", "annoying", "useless", "frustrated", "problem", "bekar",
             "gussa", "pareshan", "बेकार", "परेशान", "गुस्सा"}
_INDUSTRIES = ("clinic", "hospital", "salon", "school", "college", "bank", "restaurant", "hotel",
               "real estate", "insurance", "retail", "coaching", "dental", "gym")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


@dataclass
class ConversationContext:
    """Mirrors the 'Conversation Context Object' in the project brief (section 3.5)."""

    conversation_id: str
    current_language: str
    scenario: str
    conversation_start_time: str
    language_history: list[str] = field(default_factory=list)
    user_intent: str = ""
    entities_extracted: dict[str, Any] = field(default_factory=dict)
    conversation_history: list[dict[str, str]] = field(default_factory=list)
    turn_count: int = 0
    sentiment: str = "neutral"


class ConversationManager:
    """Tracks state, writes the audit log and computes analytics for one call."""

    def __init__(self, scenario: str, log_dir: Path, default_language: str = "en") -> None:
        self.started = datetime.now(timezone.utc)
        self.ctx = ConversationContext(
            conversation_id=str(uuid.uuid4()),
            current_language=default_language,
            scenario=scenario,
            conversation_start_time=self.started.isoformat(timespec="seconds"),
            language_history=[default_language],
        )
        self.topics: dict[str, int] = {}
        self.language_switches: list[dict[str, str]] = []
        self.scope_violations: list[dict[str, str]] = []
        self.latencies_ms: list[float] = []
        self.errors: list[str] = []
        self._sentiment_score = 0

        log_dir.mkdir(parents=True, exist_ok=True)
        stem = f"{self.started.strftime('%Y%m%dT%H%M%S')}_{self.ctx.conversation_id[:8]}"
        self.turn_log = log_dir / f"{stem}.jsonl"
        self.summary_file = log_dir / f"{stem}.summary.json"
        logger.info("Conversation %s started (scenario=%s)", self.ctx.conversation_id, scenario)

    # ------------------------------------------------------------------ language
    @property
    def current_language(self) -> str:
        return self.ctx.current_language

    def switch_language(self, new_language: str, reason: str) -> None:
        """Record a language switch (context/history is kept untouched)."""
        old = self.ctx.current_language
        if new_language == old:
            return
        self.ctx.current_language = new_language
        self.ctx.language_history.append(new_language)
        self.language_switches.append({"time": _now(), "from": old, "to": new_language, "reason": reason})
        logger.info("Language switch %s -> %s (%s)", old, new_language, reason)

    # --------------------------------------------------------------------- turns
    def log_turn(self, role: str, content: str, language: Optional[str] = None) -> None:
        """Append a turn to memory and to the JSONL audit log."""
        language = language or self.ctx.current_language
        self.ctx.conversation_history.append({"role": role, "content": content, "language": language})
        if role == "user":
            self.ctx.turn_count += 1
            self._analyse_user_text(content)
        entry = {
            "timestamp": _now(),
            "conversation_id": self.ctx.conversation_id,
            "role": role,
            "language": language,
            "content": content,
        }
        try:
            append_jsonl(self.turn_log, entry)
        except OSError:
            logger.exception("Could not write conversation log")

    def _analyse_user_text(self, text: str) -> None:
        lowered = text.lower()
        for topic, keywords in TOPIC_KEYWORDS.items():
            if any(k in lowered for k in keywords):
                self.topics[topic] = self.topics.get(topic, 0) + 1
                if not self.ctx.user_intent:
                    self.ctx.user_intent = topic
        self._extract_entities(lowered)
        words = set(re.findall(r"[\w\u0900-\u097F]+", lowered))
        self._sentiment_score += len(words & _POSITIVE) - len(words & _NEGATIVE)
        score = self._sentiment_score
        self.ctx.sentiment = "positive" if score > 0 else "negative" if score < 0 else "neutral"

    def _extract_entities(self, lowered: str) -> None:
        entities = self.ctx.entities_extracted
        m = re.search(r"(\d[\d,]*)\s*(calls?|appointments?)", lowered)
        if m:
            entities["daily_volume"] = int(m.group(1).replace(",", ""))
        m = re.search(r"(\d[\d,]*)\s*(employees|staff|people|members)", lowered)
        if m:
            entities["company_size"] = int(m.group(1).replace(",", ""))
        for name in ("google calendar", "outlook", "calendly"):
            if name in lowered:
                entities["calendar_system"] = name
        for industry in _INDUSTRIES:
            if industry in lowered:
                entities["industry"] = industry

    # ----------------------------------------------------------------- analytics
    def record_escalation(self, category: str) -> None:
        """Mark that this conversation needs human review; this does not perform a handoff."""
        self.ctx.entities_extracted["escalation_requested"] = True
        self.ctx.entities_extracted["escalation_category"] = category

    def record_scope_violation(self, category: str, matched: str, text: str, direction: str) -> None:
        """direction: 'input' (user asked out-of-scope) or 'output' (bot reply leaked)."""
        self.scope_violations.append(
            {"time": _now(), "category": category, "matched": matched, "direction": direction, "text": text}
        )

    def record_latency(self, ms: float) -> None:
        self.latencies_ms.append(ms)

    def record_error(self, message: str) -> None:
        self.errors.append(f"{_now()} {message}")

    def _latency_stats(self) -> dict[str, Any]:
        data = sorted(self.latencies_ms)
        if not data:
            return {"samples": 0}
        p95 = data[min(len(data) - 1, int(0.95 * len(data)))]
        return {
            "samples": len(data),
            "avg_ms": round(statistics.mean(data)),
            "p95_ms": round(p95),
            "max_ms": round(data[-1]),
            "pct_under_2500ms": round(100 * sum(1 for d in data if d < 2500) / len(data), 1),
            "pct_under_3000ms": round(100 * sum(1 for d in data if d < 3000) / len(data), 1),
        }

    def finalize(self) -> dict[str, Any]:
        """Write and return the end-of-call analytics summary."""
        ended = datetime.now(timezone.utc)
        summary = {
            "conversation_id": self.ctx.conversation_id,
            "scenario": self.ctx.scenario,
            "started_at": self.ctx.conversation_start_time,
            "ended_at": ended.isoformat(timespec="seconds"),
            "duration_seconds": round((ended - self.started).total_seconds(), 1),
            "turn_count": self.ctx.turn_count,
            "language_history": self.ctx.language_history,
            "language_switch_count": len(self.language_switches),
            "language_switches": self.language_switches,
            "topic_categories": self.topics,
            "user_intent": self.ctx.user_intent,
            "entities_extracted": self.ctx.entities_extracted,
            "final_sentiment": self.ctx.sentiment,
            "scope_violation_count": len(self.scope_violations),
            "scope_violations": self.scope_violations,
            "latency": self._latency_stats(),
            "error_count": len(self.errors),
            "errors": self.errors,
        }
        try:
            self.summary_file.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            logger.exception("Could not write summary")
        logger.info("Conversation %s finished: %s", self.ctx.conversation_id, self.summary_file.name)
        return summary

    def as_dict(self) -> dict[str, Any]:
        return asdict(self.ctx)

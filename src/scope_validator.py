"""Scope validation layer.

Two checks:
  * ``check``          - run on the USER's text BEFORE the LLM. If a rule fires, the bot
                         speaks a fixed, polite redirect and the LLM is never called.
  * ``audit_response`` - run on the BOT's reply AFTER it is produced, to log any leak.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Optional

logger = logging.getLogger(__name__)

_FLAGS = re.IGNORECASE | re.UNICODE


@dataclass
class ScopeResult:
    """Outcome of a scope check."""

    in_scope: bool
    category: Optional[str] = None
    action: str = "allow"  # allow | redirect | escalate
    matched: Optional[str] = None


class ScopeValidator:
    """Rule-based scope enforcement driven by the scenario YAML."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        scope = cfg["scope"]
        self._rules: list[tuple[str, str, list[re.Pattern]]] = []
        for category, rule in scope["out_of_scope"].items():
            patterns = [re.compile(p, _FLAGS) for p in rule["patterns"]]
            self._rules.append((category, rule.get("action", "redirect"), patterns))
        self._audit = [re.compile(p, _FLAGS) for p in scope.get("output_audit_patterns", [])]
        self._redirects: dict[str, dict[str, str]] = scope["redirects"]

    def check(self, text: str) -> ScopeResult:
        """Return the first out-of-scope rule matched by ``text`` (rule order = priority)."""
        if not text or not text.strip():
            return ScopeResult(in_scope=True)
        for category, action, patterns in self._rules:
            for pattern in patterns:
                match = pattern.search(text)
                if match:
                    logger.warning("Scope rule '%s' matched '%s'", category, match.group(0))
                    return ScopeResult(False, category, action, match.group(0))
        return ScopeResult(in_scope=True)

    def audit_response(self, text: str) -> ScopeResult:
        """Check the bot's own reply for leaked pricing/guarantee language."""
        for pattern in self._audit:
            match = pattern.search(text or "")
            if match:
                logger.error("Bot reply may violate scope: '%s'", match.group(0))
                return ScopeResult(False, "output_leak", "audit", match.group(0))
        return ScopeResult(in_scope=True)

    def redirect_message(self, category: str, language: str) -> str:
        """Fixed redirect text for a category in the given language (falls back to English)."""
        options = self._redirects.get(category) or self._redirects["off_topic"]
        return options.get(language) or options["en"]

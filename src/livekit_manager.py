"""LiveKit agent: wires language switching, scope enforcement, logging and tools together."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from livekit.agents import (
    Agent,
    AgentSession,
    ChatContext,
    ChatMessage,
    RunContext,
    StopResponse,
    function_tool,
)

from config.settings import LANGUAGES, Settings
from src.conversation_manager import ConversationManager
from src.language_detector import decide_language
from src.scope_validator import ScopeValidator
from src.tts_engine import switch_tts_language

logger = logging.getLogger(__name__)


class PresaleAgent(Agent):
    """Presale voice agent with bilingual handling and pre-LLM scope checks."""

    def __init__(
        self,
        *,
        instructions: str,
        cfg: dict[str, Any],
        validator: ScopeValidator,
        convo: ConversationManager,
        settings: Settings,
    ) -> None:
        super().__init__(instructions=instructions)
        self._cfg = cfg
        self._validator = validator
        self._convo = convo
        self._settings = settings

    async def on_enter(self) -> None:
        """Greet the caller as soon as the agent starts."""
        self.session.say(self._cfg["greeting"].strip())

    async def on_user_turn_completed(self, turn_ctx: ChatContext, new_message: ChatMessage) -> None:
        text = (new_message.text_content or "").strip()
        logger.info("USER TURN CALLBACK TRIGGERED")
        logger.info("Transcript received: %s", text)
        if not text:
            return

        # Language handling: keep the existing conversation context when switching.
        language, reason = decide_language(text, self._convo.current_language)
        if language != self._convo.current_language:
            self._convo.switch_language(language, reason)
            switch_tts_language(self.session.tts, language)

        # Enforce scope before the LLM sees the caller's request.
        result = self._validator.check(text)
        logger.info(
            "SCOPE CHECK: in_scope=%s, category=%s, action=%s",
            result.in_scope,
            result.category,
            result.action,
        )
        if not result.in_scope:
            category = result.category or "off_topic"
            self._convo.record_scope_violation(category, result.matched or "", text, "input")

            if result.action == "escalate":
                # Record that a human follow-up/escalation was requested.
                self._convo.ctx.entities_extracted["escalation_requested"] = True
                self._convo.ctx.entities_extracted["escalation_category"] = category
                logger.warning("Escalation path triggered for category=%s", category)

            # Emergency and complaint categories have dedicated, scenario-configured
            # responses. No LLM call is made for any out-of-scope category.
            reply = self._validator.redirect_message(category, language)
            self.session.say(reply)
            raise StopResponse()

        # Add a per-turn language instruction; do not reset chat history.
        name = LANGUAGES[language]["name"]
        note = f"[Runtime note] The caller is speaking {name}. Reply only in {name}."
        logger.info("PASSING USER MESSAGE TO OPENROUTER")
        turn_ctx.add_message(role="system", content=note)

    @function_tool
    async def schedule_followup(
        self,
        context: RunContext,
        name: str,
        preferred_date: str,
        preferred_time: str,
        contact: str,
    ) -> str:
        """Save a follow-up call or demo request after the caller agrees.

        Args:
            name: The caller's name.
            preferred_date: The day the caller prefers, for example "next Tuesday".
            preferred_time: The time the caller prefers, for example "11 AM".
            contact: The caller's phone number or email address.
        """
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "conversation_id": self._convo.ctx.conversation_id,
            "name": name,
            "preferred_date": preferred_date,
            "preferred_time": preferred_time,
            "contact": contact,
        }
        try:
            self._settings.log_dir.mkdir(parents=True, exist_ok=True)
            path = self._settings.log_dir / "followups.jsonl"
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            logger.exception("Could not save follow-up request")
            self._convo.record_error("followup_write_failed")
            return "I could not save the request. Ask the caller to email the sales team instead."
        self._convo.ctx.entities_extracted["followup_requested"] = True
        return f"Meeting request saved for {name} on {preferred_date} at {preferred_time}. Confirm politely."


def register_session_handlers(session: AgentSession, convo: ConversationManager, validator: ScopeValidator) -> None:
    """Attach conversation logging, output scope auditing and latency tracking."""
    pending = {"eou": 0.0, "ttft": 0.0}

    @session.on("conversation_item_added")
    def _on_item(ev: Any) -> None:
        item = ev.item
        role = getattr(item, "role", None)
        if role not in ("user", "assistant"):
            return
        text = (getattr(item, "text_content", None) or "").strip()
        logger.info("CONVERSATION ITEM: role=%s, text=%s", role, text)
        if not text:
            return
        convo.log_turn(role, text)
        if role == "assistant":
            audit = validator.audit_response(text)
            if not audit.in_scope:
                convo.record_scope_violation(audit.category, audit.matched or "", text, "output")

    @session.on("metrics_collected")
    def _on_metrics(ev: Any) -> None:
        metrics = ev.metrics
        kind = getattr(metrics, "type", "")
        if kind == "eou_metrics":
            pending["eou"] = float(getattr(metrics, "end_of_utterance_delay", 0.0))
        elif kind == "llm_metrics":
            pending["ttft"] = float(getattr(metrics, "ttft", 0.0))
        elif kind == "tts_metrics":
            ttfb = float(getattr(metrics, "ttfb", 0.0))
            convo.record_latency((pending["eou"] + pending["ttft"] + ttfb) * 1000)

    @session.on("error")
    def _on_error(ev: Any) -> None:
        error = getattr(ev, "error", ev)
        logger.error("Session error: %s", error)
        convo.record_error(str(error))

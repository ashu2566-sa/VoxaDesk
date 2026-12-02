"""Entrypoint.  Run:  python src/main.py dev   (local)  |  python src/main.py start  (production)."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from livekit.agents import AgentSession, JobContext, JobProcess, WorkerOptions, cli  # noqa: E402
from livekit.plugins import silero  # noqa: E402

from config.settings import Settings, load_scenario_config, load_system_prompt, setup_logging  # noqa: E402
from src.conversation_manager import ConversationManager  # noqa: E402
from src.livekit_manager import PresaleAgent, register_session_handlers  # noqa: E402
from src.llm_processor import build_llm  # noqa: E402
from src.scope_validator import ScopeValidator  # noqa: E402
from src.stt_engine import build_stt  # noqa: E402
from src.tts_engine import build_tts  # noqa: E402

setup_logging()
logger = logging.getLogger("voicebot")


def prewarm(proc: JobProcess) -> None:
    """Load the VAD model once per worker process (keeps call start-up fast)."""
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext) -> None:
    """Runs once per call (LiveKit room)."""
    settings = Settings()
    cfg = load_scenario_config(settings)
    instructions = load_system_prompt(settings, cfg)

    convo = ConversationManager(settings.scenario, settings.log_dir)
    validator = ScopeValidator(cfg)

    await ctx.connect()

    session = AgentSession(
        stt=build_stt(settings),
        llm=build_llm(settings),
        tts=build_tts(settings, "en"),
        vad=ctx.proc.userdata["vad"],
        turn_detection="vad",  # language-agnostic turn taking (works for Hindi too)
        min_endpointing_delay=0.4,
    )
    register_session_handlers(session, convo, validator)

    async def _on_shutdown() -> None:
        convo.finalize()

    ctx.add_shutdown_callback(_on_shutdown)

    agent = PresaleAgent(
        instructions=instructions, cfg=cfg, validator=validator, convo=convo, settings=settings
    )
    await session.start(agent=agent, room=ctx.room)


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm))

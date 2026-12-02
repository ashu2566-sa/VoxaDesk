"""Central configuration: environment variables, scenario YAML and prompt loading."""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Language metadata. tts_code is the BCP-47 code the Sarvam TTS/STT expects.
LANGUAGES: dict[str, dict[str, str]] = {
    "en": {"name": "English", "tts_code": "en-IN"},
    "hi": {"name": "Hindi", "tts_code": "hi-IN"},
}


@dataclass(frozen=True)
class Settings:
    """Runtime settings, read once from the environment."""

    scenario: str = os.getenv("SCENARIO", "presale")
    llm_model: str = os.getenv("LLM_MODEL", "openrouter/free")
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    llm_max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "220"))
    stt_model: str = os.getenv("STT_MODEL", "saarika:v3")
    stt_language: str = os.getenv("STT_LANGUAGE", "unknown")  # "unknown" = auto-detect
    tts_model: str = os.getenv("TTS_MODEL", "bulbul:v3")
    tts_speaker: str = os.getenv("TTS_SPEAKER", "priya")
    confirm_language_switch: bool = os.getenv("CONFIRM_LANGUAGE_SWITCH", "false").lower() == "true"
    log_dir: Path = BASE_DIR / os.getenv("LOG_DIR", "logs")
    config_dir: Path = BASE_DIR / "config"


def setup_logging() -> None:
    """Structured logging: timestamp | level | module | message."""
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def load_scenario_config(settings: Settings) -> dict[str, Any]:
    """Load config/scenarios/<scenario>_config.yaml."""
    path = settings.config_dir / "scenarios" / f"{settings.scenario}_config.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Scenario config not found: {path}")
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_system_prompt(settings: Settings, cfg: dict[str, Any]) -> str:
    """Load the scenario prompt and fill {{placeholders}} from the scenario config."""
    path = settings.config_dir / "prompts" / f"{settings.scenario}_system_prompt.txt"
    text = path.read_text(encoding="utf-8")
    company = cfg["company"]

    def bullets(items: list[str]) -> str:
        return "\n".join(f"- {i}" for i in items)

    replacements = {
        "{{company_name}}": company["name"],
        "{{bot_name}}": company["bot_name"],
        "{{product_summary}}": company["product_summary"].strip(),
        "{{knowledge_base}}": bullets(cfg["knowledge_base"]),
        "{{qualifying_questions}}": bullets(cfg["qualifying_questions"]),
        "{{sales_contact}}": company["sales_contact"],
        "{{out_of_scope_topics}}": bullets(cfg["scope"]["out_of_scope_topics_for_prompt"]),
    }
    for key, value in replacements.items():
        text = text.replace(key, value)
    return text

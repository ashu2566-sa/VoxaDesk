# VoxaDesk Presale Voicebot (LiveKit, English + Hindi)

A multilingual **presale voice agent** built on **LiveKit Agents**. It qualifies prospects through
conversation, explains product capabilities, and books follow-up meetings with a sales team, in
Indian-accented English and Hindi, and it stays strictly within its presale scope.

| Layer | Choice |
|---|---|
| Real-time framework | LiveKit Agents (Python) |
| STT | Sarvam AI Saarika (English, Hindi, Hinglish, auto language detect) |
| LLM | OpenAI `gpt-4o-mini` (configurable) |
| TTS | Sarvam AI Bulbul (`en-IN` / `hi-IN` Indian voices) |
| VAD | Silero |

## Architecture

```mermaid
flowchart TD
    U[Caller - browser / phone] <-->|WebRTC audio| LK[LiveKit Room]
    LK --> VAD[Silero VAD + turn detection]
    VAD --> STT[Sarvam STT - auto language]
    STT --> LD[Language detector<br/>explicit request > Devanagari > Hinglish markers]
    LD -->|switch TTS voice/language| TTS
    LD --> SV{Scope validator<br/>user input}
    SV -- out of scope --> RD[Fixed polite redirect<br/>EN / HI - LLM skipped]
    SV -- in scope --> LLM[OpenAI LLM<br/>scenario prompt + language note + full history]
    LLM --> TOOL[schedule_followup tool]
    LLM --> TTS[Sarvam TTS - Indian accent]
    RD --> TTS
    TTS --> LK
    LLM -. audit .-> AU[Output scope audit]
    CM[(Conversation manager<br/>JSONL log + analytics)]
    STT -.-> CM
    LLM -.-> CM
    AU -.-> CM
```

**Scope enforcement has three layers:** (1) regex rules on the *user's* text run before the LLM and
trigger a fixed redirect, (2) the system prompt forbids the same topics, (3) every bot reply is audited
for leaked prices/guarantees and logged as a violation.

**Context preservation:** language switches change only the TTS language and a per-turn runtime
note. The chat history is never reset, so the bot continues the same conversation.

## Setup

```bash
git clone <your-repo> && cd voicebot-screening-project
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                     # then fill in your keys
python src/main.py download-files                        # downloads the VAD model (once)
python src/main.py dev                                   # run the agent locally
```

Then open the **LiveKit Agents Playground** (https://agents-playground.livekit.io), connect it to your
LiveKit project, and talk to the agent.

## Configuration

| File | Purpose |
|---|---|
| `.env` | API keys, model names, voice, `CONFIRM_LANGUAGE_SWITCH` |
| `config/scenarios/presale_config.yaml` | Company/product facts, qualifying questions, out-of-scope rules, redirect replies (EN/HI), greeting |
| `config/prompts/presale_system_prompt.txt` | System prompt template (`{{placeholders}}` filled from the YAML) |
| `config/settings.py` | Loads all of the above |

To add Sales/Marketing scenarios, copy the two scenario files, rename them
`<scenario>_config.yaml` / `<scenario>_system_prompt.txt`, edit them, and set `SCENARIO=<scenario>`.

## Logs and analytics

Every call writes to `logs/`:
- `<time>_<id>.jsonl`: timestamped turn-by-turn audit trail (role, language, text)
- `<time>_<id>.summary.json`: duration, turn count, language switches, topic categories, entities,
  sentiment, scope violations, latency stats (avg / p95 / % under 2.5 s)
- `followups.jsonl`: meeting requests captured by the `schedule_followup` tool

## Tests

```bash
pytest -v
```
`test_scope_validation.py` (scope compliance in English, Hindi, Hinglish) and
`test_language_switching.py` (detection, explicit requests, context preservation, logging).

## Docker

```bash
docker build -t voxadesk-voicebot .
docker run --env-file .env voxadesk-voicebot
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Scenario config not found` | Check `SCENARIO` in `.env` matches a file in `config/scenarios/` |
| Hindi transcribed as English | Keep `STT_LANGUAGE=unknown`, speak clearly, check `SARVAM_API_KEY` |
| Bot stays in English voice after a Hindi turn | Your Sarvam plugin version may not support `update_options(target_language_code=...)`; see the log line "Could not switch TTS language" |
| High latency | Use `gpt-4o-mini`, keep `LLM_MAX_TOKENS` low, deploy close to your LiveKit region |
| No audio in Playground | Check mic permission and that `LIVEKIT_URL/KEY/SECRET` are correct |

## Roadmap

Third language (Telugu), richer sentiment analysis, call summarisation, CI + load testing, monitoring.

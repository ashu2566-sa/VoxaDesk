# VoxaDesk — Multilingual AI Presales Voice Agent

VoxaDesk is a real-time presales voice assistant built with LiveKit Agents, Sarvam AI and OpenRouter. The assistant, Anaya, speaks Indian-accented English and Hindi, switches languages during a conversation, answers product questions from a configured knowledge base, enforces presales scope and saves demo/follow-up requests.

## Technology stack

| Layer | Technology |
|---|---|
| Real-time voice and rooms | LiveKit Agents (Python) |
| Speech-to-text | Sarvam AI Saarika (automatic language detection) |
| Language handling | Local English, Hindi and Hinglish detector |
| LLM | OpenRouter API using the model configured by `LLM_MODEL` (default: `openrouter/free`) |
| Text-to-speech | Sarvam AI Bulbul (`en-IN` / `hi-IN`) |
| Voice activity detection | Silero VAD |
| Persistence | JSONL conversation, analytics and follow-up logs |
| Packaging | Docker |

## Main capabilities

- Real-time voice conversations through a LiveKit room.
- English, Hindi and Romanised Hindi (Hinglish) detection.
- Language switching without intentionally clearing the conversation history.
- Scenario-driven presales responses using the configured product knowledge base.
- Pre-LLM scope validation with fixed bilingual redirects for restricted topics.
- Separate escalation flagging for complaint/emergency categories; emergency responses direct callers to local emergency services.
- Follow-up/demo request capture through the `schedule_followup` tool.
- Conversation logs, scope audit records, analytics summaries and latency samples.

## Architecture

```mermaid
flowchart TD
    U[Caller] <-->|WebRTC audio| LK[LiveKit Room]
    LK --> VAD[Silero VAD]
    VAD --> STT[Sarvam Saarika STT]
    STT --> LD[English / Hindi / Hinglish detector]
    LD --> SV{Pre-LLM scope validator}
    SV -->|Restricted request| RR[Configured bilingual redirect]
    SV -->|Allowed request| LLM[OpenRouter LLM + presales prompt]
    LLM --> TOOL[Schedule follow-up tool]
    LLM --> TTS[Sarvam Bulbul TTS]
    RR --> TTS
    TTS --> LK
    SV -.-> LOG[Conversation and scope logs]
    LLM -.-> LOG
    TTS -.-> MET[Latency metrics]
```

## Repository structure

```text
config/
  prompts/presale_system_prompt.txt
  scenarios/presale_config.yaml
  settings.py
src/
  main.py
  livekit_manager.py
  stt_engine.py
  llm_processor.py
  tts_engine.py
  language_detector.py
  conversation_manager.py
  scope_validator.py
tests/
  test_language_switching.py
  test_scope_validation.py
docs/
  ARCHITECTURE.md
  SETUP.md
  DEPLOYMENT.md
  TROUBLESHOOTING.md
.env.example
requirements.txt
Dockerfile
```

## Prerequisites

- Python 3.11
- A LiveKit Cloud project (URL, API key and API secret)
- A Sarvam AI API key
- An OpenRouter API key and access to a model available to your account
- Docker Desktop (optional, for container execution)

## Local setup (Windows PowerShell)

```powershell
git clone https://github.com/ashu2566-sa/VoxaDesk.git
cd VoxaDesk
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and provide your credentials. Do not commit this file. Then download the VAD assets and start the worker:

```powershell
python src/main.py download-files
python src/main.py dev
```

Open the LiveKit Agents Playground, connect it to your LiveKit project/room and test the agent:
https://agents-playground.livekit.io/

## Environment variables

| Variable | Purpose |
|---|---|
| `LIVEKIT_URL` | LiveKit project WebSocket URL |
| `LIVEKIT_API_KEY` / `LIVEKIT_API_SECRET` | LiveKit credentials |
| `SARVAM_API_KEY` | Sarvam STT/TTS credential |
| `OPENROUTER_API_KEY` | OpenRouter credential used by `src/llm_processor.py` |
| `LLM_MODEL` | OpenRouter model identifier; default is `openrouter/free` |
| `LLM_TEMPERATURE` | LLM response temperature |
| `LLM_MAX_TOKENS` | Maximum completion tokens |
| `STT_MODEL` / `STT_LANGUAGE` | Saarika model and language; `unknown` enables automatic detection |
| `TTS_MODEL` / `TTS_SPEAKER` | Bulbul model and speaker |
| `SCENARIO` | Scenario config name; default `presale` |
| `LOG_DIR` / `LOG_LEVEL` | Log directory and logging verbosity |

The checked-in `.env.example` contains placeholders only. Keep real credentials in your local `.env`.

## Scenario configuration

- `config/scenarios/presale_config.yaml` contains product facts, qualifying questions, restricted-topic patterns and English/Hindi redirect messages.
- `config/prompts/presale_system_prompt.txt` contains the assistant's role, speaking style and scope instructions.
- `config/settings.py` loads environment variables and scenario files.

Only state product facts present in the scenario knowledge base. The example company and contact details are fictional placeholders and should be replaced before any real customer deployment.

## Logs and analytics

The application writes files under `logs/`:

- Per-call `*.jsonl`: timestamped user/assistant turns with language metadata.
- Per-call `*.summary.json`: duration, turn count, language switches, topic categories, extracted entities, sentiment, scope violations, errors and latency statistics.
- `followups.jsonl`: follow-up/demo requests saved by the scheduling tool.

Mount `logs/` as a persistent Docker volume if logs must survive container replacement.

## Tests

Run the automated unit tests:

```powershell
pytest -v
```

The current automated suite covers scope rules/redirects/output audits and language detection/switching/context-preservation/logging. Provider connectivity scripts, if present, are manual integration checks and require valid API credentials.

## Docker

Build the image:

```powershell
docker build -t voxadesk-agent .
```

Run with local environment variables and persistent logs (PowerShell):

```powershell
docker run -d --name voxadesk-agent --restart unless-stopped --env-file .env --mount "type=bind,source=$($PWD.Path)\logs,target=/app/logs" voxadesk-agent
docker logs -f voxadesk-agent
```

Stop the container with `docker stop voxadesk-agent`.

## Scope and safety notes

The input scope validator runs before the LLM. Requests classified as out of scope receive a fixed scenario-configured response and do not proceed to the LLM for that turn. Categories marked `escalate` are recorded in the conversation summary as escalation requests. Emergency messages receive a dedicated response asking the caller to contact local emergency services; this prototype does not contact emergency services or guarantee a human callback. Assistant output auditing records detected policy leaks for review; it is an audit layer, not a mechanism that can retract already generated speech.

## Known limitations

- `openrouter/free` availability and rate limits depend on OpenRouter's current free-model pool and account limits.
- Language detection is rule-based and may misclassify very short or ambiguous utterances.
- The escalation flag is logged for review; a production human handoff/CRM integration is not included.
- Latency values are estimates derived from the available end-of-utterance, LLM and TTS metrics. Report measured results from actual test calls rather than claiming an unmeasured SLA.

## Troubleshooting

See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for provider, audio, language-switching, quota and Docker guidance.

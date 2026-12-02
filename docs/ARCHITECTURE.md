# Architecture

See the Mermaid diagram in `README.md`.

## Components
| Module | Responsibility |
|---|---|
| `src/main.py` | Worker entrypoint, session wiring, shutdown hook |
| `src/livekit_manager.py` | `PresaleAgent` (language + scope + LLM-note per turn), session event handlers |
| `src/stt_engine.py` / `llm_processor.py` / `tts_engine.py` | Provider factories |
| `src/language_detector.py` | English/Hindi/Hinglish detection and explicit switch requests |
| `src/scope_validator.py` | Input rules, fixed redirects, output audit |
| `src/conversation_manager.py` | Context object, JSONL audit log, analytics summary |
| `config/` | Settings, scenario YAML, system prompt |

## Per-turn flow
1. STT final transcript -> `on_user_turn_completed`
2. `decide_language` (explicit > detected > unchanged) -> switch TTS if changed
3. `ScopeValidator.check`: if out of scope, `say(redirect)` + `StopResponse` (no LLM call)
4. Otherwise add runtime language note, LLM answers (may call `schedule_followup`)
5. `conversation_item_added` logs the turn and audits the bot reply
6. `metrics_collected` accumulates end-to-end latency (EOU delay + LLM TTFT + TTS TTFB)

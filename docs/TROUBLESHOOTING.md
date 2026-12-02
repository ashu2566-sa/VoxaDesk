# Troubleshooting

## Missing environment variable

**Symptom:** Startup reports that `OPENROUTER_API_KEY` or `SARVAM_API_KEY` is missing.

**Check:** Confirm that a local `.env` exists in the repository root and contains the expected variable names. The example file is `.env.example`; copy it to `.env` and replace placeholders. Restart the worker after editing.

## LiveKit worker does not connect

**Check:**
- `LIVEKIT_URL` begins with `wss://` and points to the correct project.
- The API key and secret belong to that project.
- The machine/container can access the internet and resolve the LiveKit hostname.
- Review startup output with `docker logs --tail 100 voxadesk-agent` when using Docker.

## No audio in LiveKit Playground

- Allow microphone access in the browser.
- Confirm the browser is connected to the intended LiveKit project/room.
- Check that the worker is running and registered.
- Review LiveKit and agent logs for connection or media errors.

## Hindi is transcribed as English

- Keep `STT_LANGUAGE=unknown` for automatic detection.
- Speak a complete, clear phrase rather than a single ambiguous word.
- Verify the configured Sarvam model supports the language and your API account is active.
- Inspect the transcript in the agent logs; STT transcription and the application's language detector are separate stages.

## The voice does not switch to Hindi

- Check the language decision in the logs.
- Confirm the Sarvam TTS plugin version supports updating `target_language_code` on the active TTS instance.
- Look for the log message `Could not switch TTS language`. If present, investigate plugin/API compatibility rather than assuming the transcript detector failed.

## OpenRouter rate limit or quota error

**Symptom:** HTTP 429 or a message about free-model request limits.

- This is generally a provider/account/model limit, not a LiveKit connection failure.
- Check OpenRouter's account activity and model availability.
- Wait until the provider's reset time or configure another model that your account can access.
- Avoid repeatedly restarting the worker; it will not replenish provider quota.

## Scenario config not found

Ensure `SCENARIO` matches a file named `config/scenarios/<scenario>_config.yaml` and a prompt named `config/prompts/<scenario>_system_prompt.txt`.

## Follow-up request was not saved

- Confirm the worker can write to `LOG_DIR`.
- For Docker, check that the host directory is mounted to `/app/logs`.
- Inspect `docker logs` for `Could not save follow-up request`.
- Verify the record on the host in `logs/followups.jsonl`.

## Docker container exits

Run:

```powershell
docker ps -a
docker logs --tail 150 voxadesk-agent
```

Check that the image built successfully, the environment file exists, credentials are valid and the required log directory is writable.

## Tests fail

Activate the intended virtual environment and run:

```powershell
python -m pip install -r requirements.txt
pytest -v
```

Use the first failing assertion/traceback to identify whether the issue is configuration, code, or an external provider dependency. Unit tests should not require live provider credentials.

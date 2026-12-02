# Setup guide

## Requirements

- Python 3.11
- LiveKit Cloud project credentials
- Sarvam AI API key
- OpenRouter API key
- Git
- Docker Desktop (optional)

## Windows PowerShell

Clone the repository and enter its folder:

```powershell
git clone https://github.com/ashu2566-sa/VoxaDesk.git
cd VoxaDesk
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation for the current terminal, use:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create your local environment file:

```powershell
Copy-Item .env.example .env
notepad .env
```

Fill in `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `SARVAM_API_KEY` and `OPENROUTER_API_KEY`. Keep the actual credentials only in `.env`; never commit it.

Download the VAD model and start the worker:

```powershell
python src/main.py download-files
python src/main.py dev
```

Open the LiveKit Agents Playground at https://agents-playground.livekit.io/ and connect it to the LiveKit project/room used by the worker.

## Verify installation

Run the unit tests:

```powershell
pytest -v
```

Check the dependency environment:

```powershell
pip check
```

## Provider notes

- The LLM factory reads `OPENROUTER_API_KEY` and `LLM_MODEL`.
- `LLM_MODEL=openrouter/free` selects from OpenRouter's free model pool; availability and rate limits can change. A specific model ID available to your account can be set in `.env`.
- `STT_LANGUAGE=unknown` requests automatic language detection from the configured Sarvam STT model.
- The default Sarvam settings in `.env.example` match the current project settings. Confirm that your Sarvam account supports the selected model and speaker.

## Security

- Do not upload `.env`, API keys, LiveKit secrets, or real customer call transcripts to a public repository.
- If a key is accidentally exposed, revoke/rotate it with the provider.
- Use fictional names and contact details in demos and test data.

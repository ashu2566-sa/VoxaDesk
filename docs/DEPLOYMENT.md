# Deployment guide

## Local development

Activate the virtual environment, ensure `.env` contains valid credentials, then run:

```powershell
python src/main.py dev
```

Use the LiveKit Agents Playground to join the corresponding LiveKit project/room and test the voice agent.

## Docker deployment

Build the image from the repository root:

```powershell
docker build -t voxadesk-agent .
```

Create a host log directory if it does not exist:

```powershell
New-Item -ItemType Directory -Force .\logs
```

Run the worker with environment variables and persistent log storage:

```powershell
docker run -d --name voxadesk-agent --restart unless-stopped --env-file .env --mount "type=bind,source=$($PWD.Path)\logs,target=/app/logs" voxadesk-agent
```

Inspect startup output:

```powershell
docker logs --tail 100 voxadesk-agent
docker ps
```

Follow logs:

```powershell
docker logs -f voxadesk-agent
```

Stop and remove the container when required:

```powershell
docker stop voxadesk-agent
docker rm voxadesk-agent
```

The bind mount keeps conversation and follow-up log files on the host when the container is removed. Protect the host log directory because it may contain personal information.

## Cloud VM deployment

A Linux VM can run the same Docker image. Provide the environment variables through the deployment platform's secret manager rather than embedding credentials in the image. The worker initiates an outbound connection to LiveKit; configure outbound network access and DNS for LiveKit, Sarvam AI and OpenRouter. No public inbound application port is required for this worker-only deployment.

## Production considerations

Before handling real callers:

- Replace fictional product facts, contact addresses and demo data in the scenario YAML.
- Implement a real human escalation/handoff destination; the current prototype records escalation requests but does not notify or transfer to a human.
- Set up log retention, access control and deletion policies.
- Use provider-supported model IDs with appropriate rate limits and service guarantees.
- Add monitoring/alerts and load testing.
- Measure end-to-end latency with representative calls and report actual results; do not infer an SLA from a small test sample.

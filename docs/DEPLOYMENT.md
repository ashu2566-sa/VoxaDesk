# Deployment
1. Local: `python src/main.py dev`
2. Docker: `docker build -t voxadesk-voicebot . && docker run --env-file .env voxadesk-voicebot`
3. Cloud (AWS/GCP VM or LiveKit Cloud agent hosting): run the image with the same env vars; the worker connects outbound to LiveKit, so no inbound ports are needed.


import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")
model = os.getenv("LLM_MODEL", "openrouter/free")

if not api_key:
    raise ValueError("OPENROUTER_API_KEY is missing from .env")

client = OpenAI(
    api_key=api_key,
    base_url="https://openrouter.ai/api/v1"
)

response = client.chat.completions.create(
    model=model,
    messages=[
        {
            "role": "user",
            "content": "Hello! Introduce yourself as the VoxaDesk AI assistant."
        }
    ],
    max_tokens=120
)

print("Selected model:", response.model)
print("Mistral/OpenRouter response:")
print(response.choices[0].message.content)

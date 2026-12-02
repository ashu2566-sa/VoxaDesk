import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

response = client.models.generate_content(
    model=os.getenv("LLM_MODEL", "gemini-3.5-flash"),
    contents="Reply with exactly: Gemini is working!"
)

print("Gemini response:", response.text)
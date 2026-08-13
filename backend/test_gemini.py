import os
from dotenv import load_dotenv
from google import genai

# Load variables from .env
load_dotenv()

# Get API key
api_key = os.getenv("GEMINI_API_KEY")

# Connect to Gemini
client = genai.Client(api_key=api_key)

# Send a simple message
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Can you give me a simple, one-sentence greeting in Marathi?"
)
# Print Gemini's answer
print(response.text)

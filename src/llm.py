import os
from dotenv import load_dotenv
from google import genai

# Load environment variables from the .env file
load_dotenv()

# Verify the key is actually loading
if not os.environ.get("GEMINI_API_KEY"):
    print("⚠️ Warning: GEMINI_API_KEY not found in environment or .env file!")

# Initialize the client (it automatically picks up GEMINI_API_KEY from os.environ)
client = genai.Client()

def llm_generate(prompt: str) -> str:
    """Generates Python code using the modern Google GenAI client."""
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    return response.text
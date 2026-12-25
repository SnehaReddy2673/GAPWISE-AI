
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

load_dotenv(Path(__file__).resolve().parent / ".env")

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

if not api_key:
    print("ERROR: API key not found.")
else:
    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model=model,
            contents="Explain electric current in two simple sentences."
        )

        print("SUCCESS! Gemini is responding.")
        print("\nGemini response:")
        print(response.text)

    except Exception as error:
        print("GEMINI TEST FAILED")
        print("Error type:", type(error).__name__)
        print("Error message:", str(error))

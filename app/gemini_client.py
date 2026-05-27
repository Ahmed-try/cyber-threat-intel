import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found! Check your .env file.")

client = genai.Client(api_key=GEMINI_API_KEY)

# These are YOUR available models — confirmed from your API key
PREFERRED_MODELS = [
    "gemini-2.5-flash",      # Best free model — smart + fast
    "gemini-2.0-flash",      # Fallback
    "gemini-2.0-flash-lite", # Lighter fallback
]

def _find_working_model() -> str:
    for model_name in PREFERRED_MODELS:
        try:
            client.models.generate_content(
                model=model_name,
                contents="say ok",
                config=types.GenerateContentConfig(
                    max_output_tokens=5
                )
            )
            print(f"✅ Active model: {model_name}")
            return model_name
        except Exception as e:
            print(f"⚠️  Skipping {model_name}: {e}")
            continue
    raise RuntimeError("No models available. Check your GEMINI_API_KEY.")

ACTIVE_MODEL = _find_working_model()

def ask_gemini(prompt: str) -> str:
    global ACTIVE_MODEL
    try:
        response = client.models.generate_content(
            model=ACTIVE_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=2048,
                temperature=0.2,
                top_p=0.8,
            )
        )
        return response.text
    except Exception as e:
        print(f"Model error: {e}. Trying next model...")
        ACTIVE_MODEL = _find_working_model()
        return ask_gemini(prompt)

def get_active_model_name() -> str:
    return ACTIVE_MODEL
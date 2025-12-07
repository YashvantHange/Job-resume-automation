import os
from dotenv import load_dotenv

load_dotenv()  # Load from .env if present

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY not set. Add it to your environment or .env file.")

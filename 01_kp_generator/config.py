from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_ENV_PATH = BASE_DIR.parent / ".env"

load_dotenv(dotenv_path=ROOT_ENV_PATH)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
PREFERRED_MODELS = [
    "gemini-3.0-flash",
    "gemini-3-flash-preview",
]

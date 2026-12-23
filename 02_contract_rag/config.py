import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR.parent / '.env')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '').strip()
PREFERRED_MODELS = ['gemini-3.0-flash', 'gemini-3-flash-preview']

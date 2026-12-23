from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_ENV_PATH = BASE_DIR.parent / '.env'
DB_PATH = BASE_DIR / 'leads.db'
PRICE_LIST_PATH = BASE_DIR.parent / '01_kp_generator' / 'price_list.json'
PREFERRED_MODELS = ('gemini-3.0-flash', 'gemini-3-flash-preview')


def get_api_key() -> str:
    load_dotenv(ROOT_ENV_PATH)
    return os.getenv('GEMINI_API_KEY', '').strip()

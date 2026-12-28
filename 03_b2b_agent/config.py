from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_ENV_PATH = BASE_DIR.parent / '.env'
DB_PATH = BASE_DIR / 'leads.db'
PRICE_LIST_PATH = BASE_DIR / 'price_list.json'
FALLBACK_PRICE_LIST_PATH = BASE_DIR.parent / '01_kp_generator' / 'price_list.json'
PREFERRED_MODELS = ('gemini-3.0-flash', 'gemini-3-flash-preview')
RATE_LIMIT_MAX_REQUESTS = 10
RATE_LIMIT_WINDOW_SECONDS = 60
MAX_MESSAGE_LENGTH = 1500


def get_price_list_path() -> Path:
    if PRICE_LIST_PATH.exists():
        return PRICE_LIST_PATH
    return FALLBACK_PRICE_LIST_PATH


def get_api_key() -> str:
    key = os.environ.get('GEMINI_API_KEY', '').strip()
    if key:
        return key
    if ROOT_ENV_PATH.exists():
        load_dotenv(ROOT_ENV_PATH, override=False)
    return os.environ.get('GEMINI_API_KEY', '').strip()

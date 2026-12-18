from typing import Optional
from google import genai
from config import GEMINI_API_KEY, PREFERRED_MODELS

_cached_model: Optional[str] = None


def get_client() -> genai.Client:
    """Create a Gemini API client using GEMINI_API_KEY from .env."""
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY не найден в C:\\AI_Projects\\.env")
    return genai.Client(api_key=GEMINI_API_KEY)


def select_available_model(client: genai.Client) -> str:
    """Pick the first available preferred model via ListModels."""
    global _cached_model
    if _cached_model:
        return _cached_model

    available_names: list[str] = []
    for model_info in client.models.list():
        name = getattr(model_info, "name", "") or ""
        short_name = name.removeprefix("models/")
        if short_name:
            available_names.append(short_name)

    for preferred in PREFERRED_MODELS:
        if preferred in available_names:
            _cached_model = preferred
            return preferred

    for name in available_names:
        if "gemini" in name and "flash" in name:
            _cached_model = name
            return name

    raise RuntimeError("Не найдено ни одной подходящей модели Gemini Flash через ListModels.")


def build_prompt(company_name: str, raw_request: str, tone: str) -> str:
    """Build a structured Russian B2B commercial proposal prompt."""
    if tone == "whatsapp":
        tone_instruction = (
            "Тон: короткий, живой и понятный для отправки в WhatsApp. "
            "Используй краткие абзацы, списки и уместные эмодзи, без лишней воды."
        )
    else:
        tone_instruction = (
            "Тон: официальный деловой B2B-стиль. "
            "Чёткая структура, уважительное обращение, профессиональная лексика."
        )

    return f"""Ты — опытный B2B-менеджер по продажам.
Составь готовое структурированное коммерческое предложение (КП) на русском языке от лица компании «{company_name}».

{tone_instruction}

Входные данные (сырой запрос клиента):
{raw_request}

Структура КП:
1. Заголовок / приветствие
2. Суть предложения (что именно мы предлагаем под запрос клиента)
3. Условия и параметры (сроки, объём, формат оплаты/НДС, логистика или детали реализации — аккуратно отметьте, что точная стоимость и детали подтверждаются при согласовании, если в запросе нет цены)
4. Преимущества работы с «{company_name}» (2–3 кратких пункта)
5. Призыв к действию (следующий шаг для клиента)

Верни только готовый текст КП, без вводных пояснений от себя."""


def generate_kp(company_name: str, raw_request: str, tone: str) -> tuple[str, str]:
    """Generate a B2B commercial proposal and return (proposal_text, model_used)."""
    client = get_client()
    model_name = select_available_model(client)
    prompt = build_prompt(company_name=company_name, raw_request=raw_request, tone=tone)

    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
    )
    text = (response.text or "").strip()
    if not text:
        raise RuntimeError("Модель вернула пустой ответ.")
    return text, model_name

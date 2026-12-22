import json
from typing import Any, Optional
from google import genai
from google.genai import types

from config import GEMINI_API_KEY, PREFERRED_MODELS, PRICE_LIST_PATH

_cached_model: Optional[str] = None

EXCLUDED_KEYWORDS = (
    "1.0",
    "1.5",
    "2.0",
    "2.5",
    "embedding",
    "imagen",
    "image",
    "veo",
    "tts",
    "audio",
    "live",
    "aqa",
    "robotics",
    "computer-use",
    "deep-research",
    "learnlm",
    "gemma",
    "vision",
)


def load_price_list() -> list[dict[str, Any]]:
    """Load base B2B rates in KZT (without VAT) from price_list.json."""
    if not PRICE_LIST_PATH.exists():
        return []
    return json.loads(PRICE_LIST_PATH.read_text(encoding="utf-8"))


def get_client() -> genai.Client:
    """Create a Gemini API client using GEMINI_API_KEY from .env."""
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY не найден в C:\\AI_Projects\\.env")
    return genai.Client(api_key=GEMINI_API_KEY)


def get_candidate_models(client: genai.Client) -> list[str]:
    """Discover active Gemini 3+ text models via ListModels, excluding deprecated 1.x/2.x."""
    available: list[str] = []
    for model_info in client.models.list():
        name = getattr(model_info, "name", "") or ""
        short_name = name.removeprefix("models/")
        low = short_name.lower()
        if not low.startswith(("gemini-3", "gemini-4")):
            continue
        if any(bad in low for bad in EXCLUDED_KEYWORDS):
            continue
        available.append(short_name)

    ordered: list[str] = []
    for pref in PREFERRED_MODELS:
        if pref in available and pref not in ordered:
            ordered.append(pref)

    flash_models = sorted(
        [m for m in available if "flash" in m.lower() and m not in ordered],
        reverse=True,
    )
    other_models = [m for m in available if m not in ordered and m not in flash_models]
    ordered.extend(flash_models)
    ordered.extend(other_models)

    for fallback in PREFERRED_MODELS:
        if fallback not in ordered:
            ordered.append(fallback)

    if not ordered:
        raise RuntimeError("Не найдено доступных моделей серии Gemini 3 через ListModels.")
    return ordered


def select_available_model(client: genai.Client) -> str:
    """Pick the top active Gemini 3 model via ListModels."""
    if _cached_model:
        return _cached_model
    return get_candidate_models(client)[0]


def _call_gemini(
    client: genai.Client,
    prompt: str,
    json_mode: bool = False,
) -> tuple[str, str]:
    """Call Gemini with automatic fallback across discovered Gemini 3 models."""
    global _cached_model
    candidates = get_candidate_models(client)
    if _cached_model:
        candidates = [_cached_model] + [m for m in candidates if m != _cached_model]

    gen_config = types.GenerateContentConfig(
        temperature=0.25,
        response_mime_type="application/json" if json_mode else "text/plain",
    )

    last_exc: Optional[Exception] = None
    for model_name in candidates:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=gen_config,
            )
            text = (response.text or "").strip()
            if text:
                _cached_model = model_name
                return text, model_name
        except Exception as exc:
            last_exc = exc
            continue

    raise RuntimeError(f"Ошибка вызова моделей Gemini: {last_exc}")


def build_prompt(company_name: str, raw_request: str, tone: str) -> str:
    """Build a structured Russian B2B commercial proposal prompt."""
    tone_note = (
        "короткий и чёткий стиль для WhatsApp"
        if tone == "whatsapp"
        else "официальный деловой B2B-стиль"
    )
    prices_json = json.dumps(load_price_list(), ensure_ascii=False, indent=2)
    return f"""Ты — опытный руководитель коммерческого отдела B2B-компании «{company_name}» в Казахстане (г. Актау / Мангистау).
Проанализируй сырой запрос клиента и сформируй коммерческое предложение со сметой в тенге (цены за единицу указывай БЕЗ НДС — НДС 12% рассчитывается кодом отдельно).

Стиль текста: {tone_note}.

Базовый прайс-лист компании (используй эти ставки, если позиции подходят по смыслу; если запрос из другой сферы B2B — подбери реалистичные рыночные ставки Казахстана в тенге):
{prices_json}

Сырой запрос клиента:
{raw_request}

Верни СТРОГО валидный JSON-объект следующей структуры:
{{
  "title": "Краткий заголовок КП (например: Коммерческое предложение на аренду автобуса на м/р Тенгиз)",
  "intro": "Вежливое вступление в 1–2 предложениях от лица компании под задачу клиента",
  "items": [
    {{
      "name": "Точное наименование услуги или позиции",
      "unit": "мес. / рейс / сут. / смена / шт.",
      "qty": 1,
      "price": 100000
    }}
  ],
  "terms": [
    "Конкретное условие 1 (сроки подачи, допуски на месторождение/ТШО или комплектация)",
    "Конкретное условие 2 (ГСМ, проживание и питание водителя/специалиста или логистика)",
    "Конкретное условие 3 (порядок оплаты, безналичный расчёт, срок действия КП 10 дней)"
  ],
  "closing": "Короткий деловой призыв к следующему шагу в 1 предложении"
}}"""


def _clean_json(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.removeprefix("```json").removeprefix("```").strip()
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3].strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def _format_proposal_text(
    company_name: str,
    data: dict[str, Any],
    include_vat: bool,
    tone: str,
) -> str:
    items = data.get("items") or []
    subtotal = sum(round(float(i["qty"]) * float(i["price"])) for i in items)
    vat = round(subtotal * 0.12) if include_vat else 0
    total = subtotal + vat

    def fmt(num: int) -> str:
        return f"{num:,}".replace(",", " ") + " ₸"

    lines: list[str] = []
    if tone == "whatsapp":
        lines.append(f"*{data['title']}*")
        lines.append(f"От: {company_name}\n")
        lines.append(data["intro"] + "\n")
        lines.append("*Расчёт стоимости:*")
        for idx, it in enumerate(items, 1):
            row_sum = round(float(it["qty"]) * float(it["price"]))
            lines.append(
                f"{idx}. {it['name']} — {it['qty']} {it['unit']} × {fmt(round(float(it['price'])))} = *{fmt(row_sum)}*"
            )
        lines.append("")
        if include_vat:
            lines.append(f"Сумма без НДС: {fmt(subtotal)}")
            lines.append(f"НДС 12%: {fmt(vat)}")
            lines.append(f"*ИТОГО с НДС: {fmt(total)}*")
        else:
            lines.append(f"*ИТОГО (без НДС): {fmt(total)}*")
    else:
        lines.append(data["title"].upper())
        lines.append(f"Поставщик: {company_name}\n")
        lines.append(data["intro"] + "\n")
        lines.append("Спецификация и расчёт:")
        for idx, it in enumerate(items, 1):
            row_sum = round(float(it["qty"]) * float(it["price"]))
            lines.append(
                f"{idx}. {it['name']} | {it['qty']} {it['unit']} × {fmt(round(float(it['price'])))} = {fmt(row_sum)}"
            )
        lines.append("")
        if include_vat:
            lines.append(f"Итого без НДС: {fmt(subtotal)}")
            lines.append(f"НДС (12%): {fmt(vat)}")
            lines.append(f"ВСЕГО К ОПЛАТЕ С НДС: {fmt(total)}")
        else:
            lines.append(f"ВСЕГО К ОПЛАТЕ (БЕЗ НДС): {fmt(total)}")

    terms = data.get("terms") or []
    if terms:
        lines.append("\nУсловия:")
        for term in terms:
            lines.append(f"• {term}")

    if data.get("closing"):
        lines.append("\n" + str(data["closing"]))
    return "\n".join(lines)


def generate_kp_structured(
    company_name: str,
    raw_request: str,
    tone: str = "business",
    include_vat: bool = True,
) -> tuple[dict[str, Any], str]:
    """Generate structured estimate + formatted text using active Gemini 3 models."""
    client = get_client()
    prompt = build_prompt(company_name=company_name, raw_request=raw_request, tone=tone)
    raw_text, model_name = _call_gemini(client, prompt, json_mode=True)
    parsed = _clean_json(raw_text)

    raw_items = parsed.get("items") or []
    normalized_items: list[dict[str, Any]] = []
    for item in raw_items:
        qty = max(0.5, float(item.get("qty", 1) or 1))
        if qty.is_integer():
            qty = int(qty)
        price = max(0, round(float(item.get("price", 0) or 0)))
        normalized_items.append(
            {
                "name": str(item.get("name") or "Услуга по запросу").strip(),
                "unit": str(item.get("unit") or "усл.").strip(),
                "qty": qty,
                "price": price,
            }
        )

    if not normalized_items:
        normalized_items.append(
            {"name": "Выполнение работ / услуг по запросу", "unit": "усл.", "qty": 1, "price": 250000}
        )

    result: dict[str, Any] = {
        "title": str(parsed.get("title") or "Коммерческое предложение").strip(),
        "intro": str(parsed.get("intro") or f"Компания «{company_name}» направляет расчёт по вашему запросу.").strip(),
        "items": normalized_items,
        "terms": [str(t).strip() for t in (parsed.get("terms") or []) if str(t).strip()],
        "closing": str(parsed.get("closing") or "Будем рады сотрудничеству и готовы обсудить детали.").strip(),
    }
    result["proposal"] = _format_proposal_text(
        company_name=company_name,
        data=result,
        include_vat=include_vat,
        tone=tone,
    )
    return result, model_name


def generate_kp(company_name: str, raw_request: str, tone: str) -> tuple[str, str]:
    """Backwards-compatible wrapper returning (proposal_text, model_used)."""
    result, model_name = generate_kp_structured(
        company_name=company_name,
        raw_request=raw_request,
        tone=tone,
        include_vat=True,
    )
    return result["proposal"], model_name
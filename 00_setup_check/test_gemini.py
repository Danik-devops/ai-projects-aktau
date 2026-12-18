import os
from dotenv import load_dotenv
from google import genai


def main() -> None:
    """Verify Gemini API connection, token counting, and a short generation."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found in .env")

    client = genai.Client(api_key=api_key)
    model = "gemini-3.0-flash"

    phrase_en = "Artificial intelligence helps developers write clean and modular code."
    phrase_ru = "Искусственный интеллект помогает разработчикам писать чистый и модульный код."

    try:
        tokens_en = client.models.count_tokens(model=model, contents=phrase_en).total_tokens
    except Exception:
        model = "gemini-3.5-flash-lite"
        tokens_en = client.models.count_tokens(model=model, contents=phrase_en).total_tokens
    tokens_ru = client.models.count_tokens(model=model, contents=phrase_ru).total_tokens
    diff = tokens_ru - tokens_en

    print(f"Model: {model}")
    print(f"EN tokens: {tokens_en}")
    print(f"RU tokens: {tokens_ru}")
    print(f"Difference (RU - EN): {diff:+d} tokens")

    response = client.models.generate_content(
        model=model,
        contents="Ответь одним коротким предложением на русском: готов к работе?",
    )
    print(f"Model response: {response.text.strip()}")


if __name__ == "__main__":
    main()

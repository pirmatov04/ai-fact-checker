"""Google Gemini API chaqiruvlari."""

import time
from typing import Any

from google import genai
from google.genai import types

from app.config import FALLBACK_MODEL, GEMINI_API_KEY, MODEL
from app.utils import parse_json

_RETRYABLE_ERRORS = ("429", "503", "unavailable", "high demand")
_NON_RETRYABLE_ERRORS = ("404", "401", "403", "400")
_SERVER_BUSY_MESSAGE = (
    "Gemini serveri hozir band. Bir necha daqiqadan keyin qayta urinib ko'ring."
)


class _RetriesExhausted(RuntimeError):
    """Model uchun vaqtinchalik xatolardagi retry limiti tugaganini bildiradi."""


def _generate_with_retries(
    client: Any,
    model: str,
    user: str,
    config: types.GenerateContentConfig,
    delays: tuple[int, ...],
) -> str:
    """Bitta modelga vaqtinchalik server xatolarida eksponensial backoff qo‘llaydi."""
    max_attempts = len(delays) + 1
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=user,
                config=config,
            )
            return response.text
        except Exception as exc:
            error_text = str(exc).casefold()
            if any(code in error_text for code in _NON_RETRYABLE_ERRORS):
                raise
            if not any(marker.casefold() in error_text for marker in _RETRYABLE_ERRORS):
                raise

            last_error = exc
            if attempt < max_attempts:
                delay = delays[attempt - 1]
                print(
                    f"Server band, {delay} soniyadan keyin qayta uriniladi "
                    f"(urinish {attempt}/{max_attempts})..."
                )
                time.sleep(delay)

    if last_error is None:
        raise RuntimeError("Gemini so‘rovi bajarilmadi.")
    raise _RetriesExhausted(f"{model} modelidagi urinishlar tugadi.") from last_error


def call_llm(system: str, user: str) -> str:
    """Gemini asosiy va zaxira modellarini sinab matn javobini qaytaradi."""
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY topilmadi. .env faylni tekshiring.")

    client = genai.Client(api_key=GEMINI_API_KEY)
    cfg = types.GenerateContentConfig(
        system_instruction=system,
        temperature=0,
        max_output_tokens=4096,
        response_mime_type="application/json",
    )
    try:
        return _generate_with_retries(
            client,
            MODEL,
            user,
            cfg,
            delays=(5, 10, 20, 40),
        )
    except _RetriesExhausted:
        try:
            return _generate_with_retries(
                client,
                FALLBACK_MODEL,
                user,
                cfg,
                delays=(5,),
            )
        except _RetriesExhausted as fallback_error:
            raise RuntimeError(_SERVER_BUSY_MESSAGE) from fallback_error.__cause__


def call_llm_json(system: str, user: str) -> Any:
    """JSON javobni tahlil qilib, parse xatosida bir marta qayta so‘raydi."""
    response = call_llm(system, user)
    try:
        return parse_json(response)
    except (ValueError, TypeError):
        retry_user = (
            f"{user}\n\nOldingi javob JSON sifatida o‘qilmadi. "
            "Faqat talab qilingan yaroqli JSONni qayta yubor."
        )
        try:
            return parse_json(call_llm(system, retry_user))
        except (ValueError, TypeError) as second_error:
            raise ValueError(
                "Model ikki urinishda ham yaroqli JSON qaytarmadi."
            ) from second_error

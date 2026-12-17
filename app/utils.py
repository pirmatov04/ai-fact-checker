"""Matnni me'yorlash va model JSON javobini o‘qish."""

import json
import re
import unicodedata
from typing import Any


def normalize(text: str) -> str:
    """Taqqoslash uchun Unicode va bo‘shliqlarni me'yorlaydi."""
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(normalized.split())


def parse_json(response: str) -> Any:
    """Model javobidan atrofiga matn qo‘shilgan JSONni ajratadi."""
    cleaned = response.strip()
    cleaned = re.sub(r"```(?:json)?", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.replace("```", "").strip()
    decoder = json.JSONDecoder()
    for index, character in enumerate(cleaned):
        if character in "{[":
            try:
                parsed, _ = decoder.raw_decode(cleaned[index:])
                return parsed
            except json.JSONDecodeError:
                continue
    raise json.JSONDecodeError("JSON obyekt yoki ro‘yxat topilmadi", cleaned, 0)

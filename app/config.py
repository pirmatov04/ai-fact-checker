"""Loyiha konfiguratsiyasi va ishonchli domenlar."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-2.5-flash-lite")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
MAX_CLAIMS = 3
MAX_SOURCES = 5

VERDICT_UZ: dict[str, str] = {
    "TRUE": "TO‘G‘RI",
    "FALSE": "NOTO‘G‘RI",
    "PARTIAL": "QISMAN TO‘G‘RI",
    "UNVERIFIABLE": "TASDIQLAB BO‘LMADI",
}

_DOMAINS_PATH = PROJECT_ROOT / "data" / "trusted_domains.json"
with _DOMAINS_PATH.open("r", encoding="utf-8") as _domains_file:
    TRUSTED_DOMAINS: list[str] = json.load(_domains_file)

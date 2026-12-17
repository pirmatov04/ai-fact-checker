"""Kirish matnidan tekshiriladigan da'volarni ajratish."""

from typing import Any

from app.config import MAX_CLAIMS
from app.llm import call_llm_json
from app.prompts import CLAIM_EXTRACTION_PROMPT


def extract_claims(text: str) -> list[str]:
    """Matndan ko‘pi bilan MAX_CLAIMS faktik da'voni ajratadi."""
    response: Any = call_llm_json(CLAIM_EXTRACTION_PROMPT, text)
    if not isinstance(response, dict) or not isinstance(response.get("claims"), list):
        raise ValueError("Da'vo ajratuvchi kutilgan {\"claims\": [...]} JSONni bermadi.")
    claims = [claim.strip() for claim in response["claims"] if isinstance(claim, str)]
    return [claim for claim in claims if claim][:MAX_CLAIMS]

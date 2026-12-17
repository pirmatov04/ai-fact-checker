"""Manbalardan foydalanib da'vo bo‘yicha xulosa chiqarish."""

from typing import Any

from app.config import VERDICT_UZ
from app.llm import call_llm_json
from app.prompts import VERDICT_PROMPT

VALID_VERDICTS = set(VERDICT_UZ)


def verify_claim(claim: str, sources: list[dict[str, Any]]) -> dict[str, Any]:
    """Da'voga manbalar asosida xulosa va iqtiboslar tayyorlaydi."""
    response: Any = call_llm_json(
        VERDICT_PROMPT,
        f"Da'vo:\n{claim}\n\nManbalar:\n{sources}",
    )
    if not isinstance(response, dict):
        raise ValueError("Tekshiruvchi kutilgan JSON obyektini qaytarmadi.")
    verdict = response.get("verdict")
    if verdict not in VALID_VERDICTS:
        raise ValueError(f"Noma'lum verdict: {verdict!r}")
    try:
        confidence = float(response.get("confidence"))
    except (TypeError, ValueError) as exc:
        raise ValueError("confidence son bo‘lishi kerak.") from exc
    if not 0 <= confidence <= 1:
        raise ValueError("confidence 0 va 1 oralig‘ida bo‘lishi kerak.")
    evidence = response.get("evidence", [])
    if not isinstance(evidence, list):
        raise ValueError("evidence ro‘yxat bo‘lishi kerak.")
    return {
        "claim": claim,
        "verdict": verdict,
        "confidence": confidence,
        "reasoning": str(response.get("reasoning", "")),
        "evidence": evidence,
        "sources": sources,
        "hallucination_flag": False,
    }

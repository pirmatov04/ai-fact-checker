"""To‘rt bosqichli fakt tekshirish pipeline'i."""

from typing import Any

from app.claim_extractor import extract_claims
from app.hallucination_guard import (
    apply_guard,
    llm_grounding_check,
    verify_citations,
)
from app.retriever import retrieve_sources
from app.verifier import verify_claim


def check_text(text: str) -> dict[str, Any]:
    """Matnni da'vo ajratish, RAG, tekshirish va guard bosqichlaridan o‘tkazadi."""
    if not text.strip():
        raise ValueError("Tekshiriladigan matn bo‘sh bo‘lmasligi kerak.")

    claims = extract_claims(text)
    results: list[dict[str, Any]] = []
    for claim in claims:
        sources = retrieve_sources(claim)
        if not sources:
            results.append(
                {
                    "claim": claim,
                    "verdict": "UNVERIFIABLE",
                    "confidence": 0.0,
                    "reasoning": "Ishonchli domenlardan manba topilmadi.",
                    "evidence": [],
                    "sources": [],
                    "hallucination_flag": False,
                    "hallucination_issues": [],
                }
            )
            continue

        result = verify_claim(claim, sources)
        issues = verify_citations(result, sources)
        audit = llm_grounding_check(result, sources)
        if not audit["grounded"]:
            issues.extend(audit["unsupported_statements"] or ["Reasoning manbalar bilan asoslanmagan."])
        if not audit["verdict_consistent"]:
            issues.append("LLM auditor verdictni manbalarga mos deb topmadi.")
        results.append(apply_guard(result, issues))

    return {"claims": results}

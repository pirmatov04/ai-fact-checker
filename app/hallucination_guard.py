"""Iqtiboslarni kod orqali va xulosani LLM auditor orqali tekshirish."""

from typing import Any

from app.llm import call_llm_json
from app.prompts import HALLUCINATION_CHECK_PROMPT
from app.utils import normalize


def verify_citations(
    result: dict[str, Any], sources: list[dict[str, Any]]
) -> list[str]:
    """Iqtibos source_id, so‘zma-so‘z moslik va dalil mavjudligini tekshiradi."""
    source_by_id = {str(source.get("id")): source for source in sources}
    issues: list[str] = []
    evidence = result.get("evidence", [])
    if not isinstance(evidence, list):
        return ["evidence ro‘yxat formatida emas."]

    if result.get("verdict") in {"TRUE", "FALSE", "PARTIAL"} and not evidence:
        issues.append("Xulosa dalil iqtibosisiz berilgan.")

    for index, item in enumerate(evidence, start=1):
        if not isinstance(item, dict):
            issues.append(f"{index}-dalil obyekt formatida emas.")
            continue
        source = source_by_id.get(str(item.get("source_id")))
        if source is None:
            issues.append(f"{index}-dalilda mavjud bo‘lmagan source_id ishlatilgan.")
            continue
        quote = item.get("quote")
        content = str(source.get("content", ""))
        if not isinstance(quote, str) or not quote.strip():
            issues.append(f"{index}-dalilda iqtibos yo‘q.")
        elif len(quote.split()) > 15:
            issues.append(f"{index}-dalil iqtibosi 15 so‘zdan uzun.")
        elif normalize(quote) not in normalize(content):
            issues.append(f"{index}-dalil iqtibosi manba matnida topilmadi.")
    return issues


def llm_grounding_check(
    result: dict[str, Any], sources: list[dict[str, Any]]
) -> dict[str, Any]:
    """LLM auditordan reasoning va verdict mosligini tekshirishni so‘raydi."""
    response: Any = call_llm_json(
        HALLUCINATION_CHECK_PROMPT,
        f"Tekshiruvchi xulosasi:\n{result}\n\nManbalar:\n{sources}",
    )
    if not isinstance(response, dict):
        raise ValueError("LLM auditor kutilgan JSON obyektini qaytarmadi.")
    if not isinstance(response.get("grounded"), bool):
        raise ValueError("LLM auditor grounded boolean qiymatini bermadi.")
    if not isinstance(response.get("verdict_consistent"), bool):
        raise ValueError("LLM auditor verdict_consistent boolean qiymatini bermadi.")
    unsupported = response.get("unsupported_statements", [])
    if not isinstance(unsupported, list):
        raise ValueError("LLM auditor unsupported_statements ro‘yxatini bermadi.")
    if not all(isinstance(statement, str) for statement in unsupported):
        raise ValueError("LLM auditor tasdiqlanmagan fikrlarni matn ko‘rinishida bermadi.")
    return {
        "grounded": response["grounded"],
        "unsupported_statements": unsupported,
        "verdict_consistent": response["verdict_consistent"],
    }


def apply_guard(
    result: dict[str, Any], issues: list[str] | None = None
) -> dict[str, Any]:
    """Muammo bo‘lsa natijani UNVERIFIABLE qilib, asl verdictni saqlaydi."""
    guarded = dict(result)
    problems = list(issues or [])
    if problems:
        guarded["original_verdict"] = guarded.get("verdict")
        guarded["verdict"] = "UNVERIFIABLE"
        guarded["confidence"] = min(float(guarded.get("confidence", 0)), 0.3)
        guarded["hallucination_flag"] = True
        guarded["hallucination_issues"] = problems
    else:
        guarded.setdefault("hallucination_flag", False)
        guarded["hallucination_issues"] = []
    return guarded

"""Hallucination guard uchun API talab qilmaydigan testlar."""

from app.hallucination_guard import apply_guard, verify_citations


def make_result(
    verdict: str = "TRUE", evidence: list[dict[str, object]] | None = None
) -> dict[str, object]:
    """Test uchun minimal xulosa tuzadi."""
    return {
        "claim": "Sinov da'vosi",
        "verdict": verdict,
        "confidence": 0.9,
        "evidence": evidence if evidence is not None else [],
    }


def test_exact_quote_has_no_citation_issue() -> None:
    """Manba ichidagi aniq iqtibos muammo tug‘dirmaydi."""
    result = make_result(
        evidence=[{"source_id": 1, "quote": "Suv hayot uchun zarur.", "stance": "supports"}]
    )
    sources = [{"id": 1, "content": "Suv hayot uchun zarur. U barcha tirik mavjudotlarga kerak."}]
    assert verify_citations(result, sources) == []


def test_fake_quote_is_detected() -> None:
    """Manba matnida bo‘lmagan iqtibos aniqlanadi."""
    result = make_result(
        evidence=[{"source_id": 1, "quote": "Bu soxta iqtibos.", "stance": "supports"}]
    )
    sources = [{"id": 1, "content": "Manbada boshqa jumla bor."}]
    assert any("topilmadi" in issue for issue in verify_citations(result, sources))


def test_missing_source_id_is_detected() -> None:
    """Mavjud bo‘lmagan source_id aniqlanadi."""
    result = make_result(
        evidence=[{"source_id": 9, "quote": "Haqiqiy jumla.", "stance": "supports"}]
    )
    sources = [{"id": 1, "content": "Haqiqiy jumla."}]
    assert any("source_id" in issue for issue in verify_citations(result, sources))


def test_true_verdict_without_evidence_is_detected() -> None:
    """Dalilsiz TRUE xulosa muammo sifatida qaytariladi."""
    assert any(
        "dalil" in issue.lower() for issue in verify_citations(make_result(), [])
    )


def test_guard_downgrades_problematic_verdict() -> None:
    """Muammoli xulosa UNVERIFIABLE va ko‘pi bilan 0.3 ishonchga tushadi."""
    guarded = apply_guard(make_result(), ["Iqtibos soxta."])
    assert guarded["verdict"] == "UNVERIFIABLE"
    assert guarded["confidence"] <= 0.3
    assert guarded["hallucination_flag"] is True
    assert guarded["original_verdict"] == "TRUE"


def test_guard_preserves_verdict_without_issues() -> None:
    """Muammo bo‘lmasa verdict o‘zgarmaydi."""
    result = make_result(verdict="PARTIAL")
    guarded = apply_guard(result, [])
    assert guarded["verdict"] == "PARTIAL"
    assert guarded["hallucination_flag"] is False

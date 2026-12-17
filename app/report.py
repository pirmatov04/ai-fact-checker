"""Tekshiruv natijasini o‘qishli ko‘rinishda chiqarish."""

from typing import Any

from app.config import VERDICT_UZ


def print_report(report: dict[str, Any]) -> None:
    """Da'volar, verdictlar, dalillar, manbalar va ogohlantirishlarni chiqaradi."""
    claims = report.get("claims", [])
    if not claims:
        print("Tekshiriladigan faktik da'vo topilmadi.")
        return

    for index, result in enumerate(claims, start=1):
        verdict = result.get("verdict", "UNVERIFIABLE")
        print(f"\n{index}. Da'vo: {result.get('claim', '')}")
        print(f"   Xulosa: {VERDICT_UZ.get(verdict, verdict)}")
        print(f"   Ishonch: {float(result.get('confidence', 0)):.0%}")
        print(f"   Izoh: {result.get('reasoning', '')}")

        for evidence in result.get("evidence", []):
            print(
                f"   Iqtibos [{evidence.get('source_id')} / "
                f"{evidence.get('stance', '')}]: “{evidence.get('quote', '')}”"
            )
        for source in result.get("sources", []):
            print(
                f"   Manba [{source.get('id')}]: {source.get('title', '')} — "
                f"{source.get('url', '')}"
            )
        if result.get("hallucination_flag"):
            details = "; ".join(result.get("hallucination_issues", []))
            print(f"   ⚠ Gallyutsinatsiya ogohlantirishi: {details}")

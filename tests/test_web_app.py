"""Streamlit interfeysining tashqi APIsiz UI testlari."""

from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def _mock_report(verdict: str = "TRUE", hallucination_flag: bool = False) -> dict:
    """UI holatlarini tekshirish uchun API'siz test hisoboti yaratadi."""
    return {
        "claims": [
            {
                "claim": "Manba matnidagi tekshiriladigan da'vo.",
                "verdict": verdict,
                "confidence": 0.95,
                "reasoning": "Manba iqtibosi da'voni qo'llab-quvvatlaydi.",
                "evidence": [
                    {
                        "source_id": 1,
                        "quote": (
                            "Missing citation" if hallucination_flag else "Paris, France"
                        ),
                        "stance": "supports",
                    }
                ],
                "sources": [
                    {
                        "id": 1,
                        "title": "Namuna manba",
                        "url": "https://example.com/article",
                        "content": "The landmark is located in PARIS,   FRANCE.",
                    }
                ],
                "hallucination_flag": hallucination_flag,
                "hallucination_issues": (
                    ["Iqtibos manba matnida topilmadi."]
                    if hallucination_flag
                    else []
                ),
                "original_verdict": "TRUE" if hallucination_flag else None,
            }
        ]
    }


def _run_with_report(report: dict) -> AppTest:
    """Mock pipeline hisoboti bilan Streamlit sahifasini ishga tushiradi."""
    with (
        patch("app.config.GEMINI_API_KEY", "test-key"),
        patch("app.config.TAVILY_API_KEY", "test-key"),
        patch("app.pipeline.check_text", return_value=report),
    ):
        app = AppTest.from_file(str(APP_PATH)).run()
        app.text_area(key="claim_text").set_value("Sinov da'vosi.")
        app.form_submit_button[0].click().run()
    return app


def _claim_card_html(app: AppTest) -> str:
    """Da’vo panelining HTML qismini qaytaradi."""
    blocks = [str(element.value) for element in app.markdown]
    start = next(
        index for index, value in enumerate(blocks) if 'class="claim-copy"' in value
    )
    end = next(
        (
            index
            for index in range(start + 1, len(blocks))
            if 'class="source-copy"' in blocks[index]
        ),
        len(blocks),
    )
    return "\n".join(blocks[start:end])


def test_web_app_renders_empty_state_and_persistent_warning() -> None:
    """Sahifa tekshiruvsiz ochilib, doimiy ogohlantirishni ko‘rsatadi."""
    app = AppTest.from_file(str(APP_PATH)).run()

    assert not app.exception
    assert app.text_area(key="claim_text").value == ""
    assert any("Sun&#x27;iy intellekt ham adashadi" in str(item.value) for item in app.markdown)


def test_empty_submission_shows_input_message() -> None:
    """Bo‘sh matn yuborilganda foydalanuvchiga aniq xabar ko‘rsatiladi."""
    app = AppTest.from_file(str(APP_PATH)).run()
    app.form_submit_button[0].click().run()

    assert not app.exception
    assert any(
        "Avval matn kiriting yoki fayl tanlang" in item.value for item in app.error
    )


def test_true_result_shows_confidence_and_highlighted_citation() -> None:
    """TO‘G‘RI xulosada ishonch va normallashtirilgan iqtibos ajratiladi."""
    app = _run_with_report(_mock_report())
    claim_html = _claim_card_html(app)
    source_html = "\n".join(
        str(item.value)
        for item in app.markdown
        if 'class="source-copy"' in str(item.value)
    )

    assert not app.exception
    assert "TO‘G‘RI" in claim_html
    assert "Ishonch 95%" in claim_html
    assert 'class="confidence-bar confidence-true"' in claim_html
    assert "<mark>PARIS,   FRANCE</mark>" in source_html
    assert 'target="_blank" rel="noopener noreferrer"' in source_html


def test_unverifiable_result_hides_confidence_bar() -> None:
    """TASDIQLAB BO‘LMADI natijasida ishonch foizi yoki chizig‘i ko‘rinmaydi."""
    report = _mock_report("UNVERIFIABLE")
    report["claims"][0]["evidence"] = []
    app = _run_with_report(report)
    claim_html = _claim_card_html(app)

    assert not app.exception
    assert "TASDIQLAB BO‘LMADI" in claim_html
    assert "Yetarli dalil yo‘q" in claim_html
    assert "confidence-bar" not in claim_html
    assert "Ishonch " not in claim_html


def test_hallucination_result_shows_warning_and_original_verdict() -> None:
    """Himoya belgisi ogohlantirishni chiqarib, ishonchni yashiradi."""
    app = _run_with_report(_mock_report("UNVERIFIABLE", hallucination_flag=True))
    claim_html = _claim_card_html(app)
    page_html = "\n".join(str(item.value) for item in app.markdown)

    assert not app.exception
    assert (
        "Iqtibos manbada topilmadi. Xulosa tasdiqlanmagan sifatida belgilandi."
        in page_html
    )
    assert "Model dastlab: TO‘G‘RI degan edi" in page_html
    assert "<mark>" not in page_html
    assert "protection-fail" in claim_html
    assert "confidence-bar" not in claim_html


def test_user_and_source_html_is_escaped() -> None:
    """Da’vo va manba ichidagi HTML teglari bajariladigan markup bo‘lmaydi."""
    report = _mock_report()
    report["claims"][0]["claim"] = "<script>alert(1)</script>"
    report["claims"][0]["sources"][0]["title"] = "<img src=x onerror=alert(1)>"
    report["claims"][0]["sources"][0]["content"] = (
        "Text with <script>alert(1)</script> in Paris, France."
    )
    app = _run_with_report(report)
    claim_html = _claim_card_html(app)
    page_html = "\n".join(str(item.value) for item in app.markdown)

    assert not app.exception
    assert "<script>" not in claim_html
    assert "&lt;script&gt;" in claim_html
    assert "<img " not in page_html
    assert "&lt;img" in page_html

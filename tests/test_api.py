"""Backend API uchun tashqi Gemini yoki Tavily chaqiruvlarisiz testlar."""

from collections import defaultdict, deque
from unittest.mock import patch

from fastapi.testclient import TestClient
from pytest import MonkeyPatch

import api


def _client(monkeypatch: MonkeyPatch) -> TestClient:
    """Sinov uchun kirish kodi va API kalitlarini sozlaydi."""
    monkeypatch.setattr(api, "ACCESS_CODE", "test-access-code")
    monkeypatch.setattr(api, "GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr(api, "TAVILY_API_KEY", "test-tavily-key")
    return TestClient(api.app)


def test_health_endpoint_is_available() -> None:
    """Hosting tekshiruvi API kalitlarisiz javob beradi."""
    response = TestClient(api.app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_check_requires_access_code(monkeypatch) -> None:
    """Noto‘g‘ri kirish kodi pipeline chaqirilishidan oldin rad etiladi."""
    client = _client(monkeypatch)

    with patch("api.check_text") as check_text:
        response = client.post(
            "/api/check",
            json={"text": "Test claim"},
            headers={"X-Access-Code": "wrong-code"},
        )

    assert response.status_code == 401
    check_text.assert_not_called()


def test_check_refuses_short_server_access_code(monkeypatch) -> None:
    """Zaif yoki sozlanmagan server kodi bilan API ochilmaydi."""
    client = _client(monkeypatch)
    monkeypatch.setattr(api, "ACCESS_CODE", "short")

    response = client.post(
        "/api/check",
        json={"text": "Test claim"},
        headers={"X-Access-Code": "short"},
    )

    assert response.status_code == 503


def test_html_file_origin_can_call_api_preflight() -> None:
    """Mahalliy HTML faylining null origin so‘rovlari CORS orqali o‘tadi."""
    response = TestClient(api.app).options(
        "/api/check",
        headers={
            "Origin": "null",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-access-code",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "*"


def test_check_returns_pipeline_report(monkeypatch) -> None:
    """To‘g‘ri kod bilan mavjud pipeline natijasi qaytariladi."""
    client = _client(monkeypatch)
    report = {"claims": [{"claim": "Sample", "verdict": "TRUE"}]}

    with patch("api.check_text", return_value=report) as check_text:
        response = client.post(
            "/api/check",
            json={"text": "Sample text"},
            headers={"X-Access-Code": "test-access-code"},
        )

    assert response.status_code == 200
    assert response.json() == report
    check_text.assert_called_once_with("Sample text")


def test_check_rejects_oversized_text(monkeypatch) -> None:
    """Haddan tashqari katta so‘rov pipeline'ga uzatilmaydi."""
    client = _client(monkeypatch)

    response = client.post(
        "/api/check",
        json={"text": "x" * (api.MAX_TEXT_LENGTH + 1)},
        headers={"X-Access-Code": "test-access-code"},
    )

    assert response.status_code == 422


def test_check_reports_missing_server_keys(monkeypatch) -> None:
    """Backend kalitlari bo‘lmasa tekshiruvni boshlamaydi."""
    client = _client(monkeypatch)
    monkeypatch.setattr(api, "GEMINI_API_KEY", "")

    with patch("api.check_text") as check_text:
        response = client.post(
            "/api/check",
            json={"text": "Test claim"},
            headers={"X-Access-Code": "test-access-code"},
        )

    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]
    check_text.assert_not_called()


def test_check_enforces_hourly_limit(monkeypatch) -> None:
    """Bir mijoz uchun soatlik so‘rov chegarasi qo‘llanadi."""
    client = _client(monkeypatch)
    monkeypatch.setattr(api, "RATE_LIMIT_REQUESTS", 1)
    monkeypatch.setattr(api, "_request_times", defaultdict(deque))
    with patch("api.check_text", return_value={"claims": []}):
        first = client.post(
            "/api/check",
            json={"text": "First"},
            headers={"X-Access-Code": "test-access-code"},
        )
        second = client.post(
            "/api/check",
            json={"text": "Second"},
            headers={"X-Access-Code": "test-access-code"},
        )

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.headers["retry-after"]

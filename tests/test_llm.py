"""Gemini adapteri va JSON qayta urinishlari uchun testlar."""

from typing import Any

import pytest

import app.llm as llm


def test_call_llm_retries_rate_limit_with_expected_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Asosiy modelda 429 javobidan keyin besh urinishni bajaradi."""
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "test-key")
    sleeps: list[int] = []
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)

    class FakeModels:
        """So‘rovni va konfiguratsiyani qayd etuvchi Gemini soxta klienti."""

        calls = 0
        request: dict[str, Any] = {}

        def generate_content(self, **kwargs: Any) -> Any:
            self.calls += 1
            self.request = kwargs
            if self.calls < 5:
                raise RuntimeError("429 quota exceeded")
            return type("Response", (), {"text": '{"ok": true}'})()

    models = FakeModels()
    monkeypatch.setattr(
        llm.genai, "Client", lambda **kwargs: type("Client", (), {"models": models})()
    )

    assert llm.call_llm("system", "user") == '{"ok": true}'
    assert sleeps == [5, 10, 20, 40]
    assert models.request["model"] == llm.MODEL
    assert models.request["contents"] == "user"
    config = models.request["config"]
    assert config.system_instruction == "system"
    assert config.temperature == 0
    assert config.max_output_tokens == 4096
    assert config.response_mime_type == "application/json"


def test_call_llm_json_retries_invalid_json_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Yaroqsiz JSON javobidan keyin bir marta qayta so‘raydi."""
    responses = iter(("not json", "```json\n{\"claims\": []}\n```"))
    calls: list[str] = []

    def fake_call_llm(system: str, user: str) -> str:
        calls.append(user)
        return next(responses)

    monkeypatch.setattr(llm, "call_llm", fake_call_llm)

    assert llm.call_llm_json("system", "original") == {"claims": []}
    assert len(calls) == 2
    assert "original" in calls[1]


def test_call_llm_does_not_retry_non_rate_limit_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """429 bo‘lmagan Gemini xatosini darhol qaytaradi."""
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "test-key")

    class FailingModels:
        """Har bir so‘rovda doimiy xato beruvchi soxta klient."""

        def generate_content(self, **kwargs: Any) -> Any:
            raise RuntimeError("invalid request")

    models = FailingModels()
    monkeypatch.setattr(
        llm.genai, "Client", lambda **kwargs: type("Client", (), {"models": models})()
    )
    monkeypatch.setattr(
        llm.time,
        "sleep",
        lambda seconds: pytest.fail("429 bo‘lmagan xato qayta urinmasligi kerak"),
    )

    with pytest.raises(RuntimeError, match="invalid request"):
        llm.call_llm("system", "user")


def test_call_llm_uses_fallback_after_primary_retries_exhausted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Asosiy model tugagach zaxira modelga o‘tib, natijani qaytaradi."""
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "test-key")
    sleeps: list[int] = []
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)

    class FakeModels:
        """Asosiy modelda xato, zaxira modelda muvaffaqiyat qaytaradi."""

        calls: list[str] = []

        def generate_content(self, **kwargs: Any) -> Any:
            self.calls.append(kwargs["model"])
            if kwargs["model"] == llm.MODEL:
                raise RuntimeError("503 UNAVAILABLE")
            return type("Response", (), {"text": '{"ok": true}'})()

    models = FakeModels()
    monkeypatch.setattr(
        llm.genai, "Client", lambda **kwargs: type("Client", (), {"models": models})()
    )

    assert llm.call_llm("system", "user") == '{"ok": true}'
    assert models.calls == [llm.MODEL] * 5 + [llm.FALLBACK_MODEL]
    assert sleeps == [5, 10, 20, 40]


def test_call_llm_raises_after_primary_and_fallback_are_exhausted(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Ikkala modeldagi vaqtinchalik xatolar aniq yakuniy xabar beradi."""
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "test-key")
    sleeps: list[int] = []
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)

    class FailingModels:
        """Har qanday modelda vaqtinchalik server xatosi qaytaradi."""

        calls: list[str] = []

        def generate_content(self, **kwargs: Any) -> Any:
            self.calls.append(kwargs["model"])
            raise RuntimeError("high demand")

    models = FailingModels()
    monkeypatch.setattr(
        llm.genai, "Client", lambda **kwargs: type("Client", (), {"models": models})()
    )

    with pytest.raises(RuntimeError, match="Gemini serveri hozir band"):
        llm.call_llm("system", "user")

    assert len(models.calls) == 7
    assert sleeps == [5, 10, 20, 40, 5]
    assert "urinish 1/5" in capsys.readouterr().out


@pytest.mark.parametrize("error_code", ["400", "401", "403", "404"])
def test_call_llm_does_not_retry_client_errors(
    monkeypatch: pytest.MonkeyPatch,
    error_code: str,
) -> None:
    """Ko‘rsatilgan mijoz xatolarida qayta urinishsiz darhol to‘xtaydi."""
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "test-key")
    calls = 0

    class ClientErrorModels:
        """Ko‘rsatilgan mijoz xatosini qaytaradi."""

        def generate_content(self, **kwargs: Any) -> Any:
            nonlocal calls
            calls += 1
            raise RuntimeError(f"{error_code} request error")

    models = ClientErrorModels()
    monkeypatch.setattr(
        llm.genai, "Client", lambda **kwargs: type("Client", (), {"models": models})()
    )
    monkeypatch.setattr(
        llm.time,
        "sleep",
        lambda seconds: pytest.fail("Mijoz xatosida qayta urinish bo‘lmasligi kerak"),
    )

    with pytest.raises(RuntimeError, match=error_code):
        llm.call_llm("system", "user")
    assert calls == 1

"""Model JSON javoblarini tahlil qilish uchun testlar."""

import pytest

from app.utils import parse_json


@pytest.mark.parametrize(
    "response",
    [
        '{"claims": ["fakt"]}',
        'Natija:\n```json\n{"claims": ["fakt"]}\n```\nTayyor.',
        "Javob: ```\n[1, 2, 3]\n```",
    ],
)
def test_parse_json_accepts_fences_and_surrounding_text(response: str) -> None:
    """Oddiy, fenced va ortiqcha matnli JSON javoblarni o‘qiydi."""
    parsed = parse_json(response)
    assert parsed in ({"claims": ["fakt"]}, [1, 2, 3])


def test_parse_json_raises_when_json_is_missing() -> None:
    """JSON bo‘lmagan javobda aniq parse xatosi beradi."""
    with pytest.raises(ValueError):
        parse_json("JSON javobi yo‘q")

"""AI Fact Checker uchun Streamlit veb interfeysi."""

import html
import json
import re
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

import streamlit as st
from google.genai.errors import APIError as GeminiAPIError

from app.config import GEMINI_API_KEY, TAVILY_API_KEY, VERDICT_UZ
from app.pipeline import check_text
from app.ui_styles import load_ui_styles
from app.utils import normalize

st.set_page_config(
    page_title="AI Fact Checker",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="collapsed",
)
load_ui_styles()

_VERDICT_PRESENTATION = {
    "TRUE": ("✓", "verdict-true"),
    "FALSE": ("✕", "verdict-false"),
    "PARTIAL": ("◐", "verdict-partial"),
    "UNVERIFIABLE": ("?", "verdict-unknown"),
}
_FOOTER_WARNING = (
    "Sun'iy intellekt ham adashadi. Manbalar va xulosalar mukammal kafolat emas. "
    "Muhim qarorlar uchun havolalarni ochib, asl kontekstni o'zingiz tekshiring."
)
_PROCESS_STEPS = (
    "Da'volar ajratilmoqda",
    "Manbalar qidirilmoqda",
    "Xulosa chiqarilmoqda",
    "Iqtiboslar tekshirilmoqda",
)


def _escape(value: Any) -> str:
    """HTML ichida ko‘rsatiladigan qiymatni xavfsiz matnga aylantiradi."""
    return html.escape(str(value), quote=True)


def _normalized_text_with_offsets(text: str) -> tuple[str, list[tuple[int, int]]]:
    """Normallashtirilgan matn belgilarini asl matn oralig‘iga bog‘laydi."""
    normalized_parts: list[str] = []
    offsets: list[tuple[int, int]] = []
    previous_end = 0

    for token in re.finditer(r"\S+", text):
        normalized_token = normalize(token.group())
        if not normalized_token:
            continue
        if normalized_parts:
            normalized_parts.append(" ")
            offsets.append((previous_end, token.start()))

        raw_length = token.end() - token.start()
        normalized_length = len(normalized_token)
        for position, character in enumerate(normalized_token):
            start = token.start() + (position * raw_length // normalized_length)
            end = token.start() + (
                (position + 1) * raw_length + normalized_length - 1
            ) // normalized_length
            end = min(token.end(), max(start + 1, end))
            normalized_parts.append(character)
            offsets.append((start, end))
        previous_end = token.end()

    return "".join(normalized_parts), offsets


def _find_quote_span(text: str, quote: str) -> tuple[int, int] | None:
    """Manba matnidan iqtibosning normallashtirilgan joyini topadi."""
    normalized_quote = normalize(quote)
    if not normalized_quote:
        return None

    normalized_text, offsets = _normalized_text_with_offsets(text)
    if normalized_text != normalize(text):
        return None

    position = normalized_text.find(normalized_quote)
    if position < 0 or position + len(normalized_quote) > len(offsets):
        return None
    return offsets[position][0], offsets[position + len(normalized_quote) - 1][1]


def _render_source_copy(content: str, quotes: list[str]) -> str:
    """Manba matnidan iqtibos atrofidagi xavfsiz, belgilangan parchani qaytaradi."""
    matched_spans = [
        span
        for quote in quotes
        if (span := _find_quote_span(content, quote)) is not None
    ]
    if matched_spans:
        first_start, first_end = min(matched_spans)
        excerpt_start = max(0, first_start - 300)
        excerpt_end = min(len(content), first_end + 300)
        visible_spans = sorted(
            (start, end)
            for start, end in matched_spans
            if start >= excerpt_start and end <= excerpt_end
        )
    else:
        excerpt_start = 0
        excerpt_end = min(len(content), 600)
        visible_spans = []

    merged_spans: list[tuple[int, int]] = []
    for start, end in visible_spans:
        if merged_spans and start <= merged_spans[-1][1]:
            merged_spans[-1] = (
                merged_spans[-1][0],
                max(merged_spans[-1][1], end),
            )
        else:
            merged_spans.append((start, end))

    parts: list[str] = []
    cursor = excerpt_start
    for start, end in merged_spans:
        parts.append(_escape(content[cursor:start]))
        parts.append(f"<mark>{_escape(content[start:end])}</mark>")
        cursor = end
    parts.append(_escape(content[cursor:excerpt_end]))

    prefix = "…" if excerpt_start > 0 else ""
    suffix = "…" if excerpt_end < len(content) else ""
    return prefix + "".join(parts) + suffix


def _check_protection(
    evidence: list[dict[str, Any]],
    sources: list[dict[str, Any]],
    result: dict[str, Any],
) -> tuple[bool, bool, bool]:
    """Iqtibos, manba raqami va xulosa himoya holatlarini hisoblaydi."""
    source_by_id = {str(source.get("id")): source for source in sources}
    source_ids_valid = bool(evidence) and all(
        str(item.get("source_id")) in source_by_id for item in evidence
    )
    quotes_valid = bool(evidence) and all(
        normalize(str(item.get("quote", "")))
        in normalize(
            str(
                source_by_id.get(str(item.get("source_id")), {}).get(
                    "content", ""
                )
            )
        )
        for item in evidence
    )
    issues = result.get("hallucination_issues", [])
    verdict_consistent = not bool(result.get("hallucination_flag")) and not any(
        "verdict" in str(issue).lower() for issue in issues
    )
    return quotes_valid, source_ids_valid, verdict_consistent


def _render_claim_panel(
    result: dict[str, Any],
    evidence: list[dict[str, Any]],
    sources: list[dict[str, Any]],
) -> None:
    """Da’vo, tarjima qilingan xulosa va himoya tekshiruvlarini ko‘rsatadi."""
    verdict = str(result.get("verdict", "UNVERIFIABLE"))
    if verdict not in _VERDICT_PRESENTATION:
        verdict = "UNVERIFIABLE"
    icon, verdict_class = _VERDICT_PRESENTATION[verdict]
    verdict_label = VERDICT_UZ.get(verdict, verdict)
    claim = _escape(result.get("claim", ""))
    reasoning = _escape(str(result.get("reasoning", "")).strip())
    hallucination_flag = bool(result.get("hallucination_flag"))

    st.markdown(
        f'<div class="panel-kicker">Da’vo</div>'
        f'<div class="claim-copy">{claim}</div>'
        f'<span class="verdict-pill {verdict_class}">'
        f'{_escape(icon)} {_escape(verdict_label)}</span>',
        unsafe_allow_html=True,
    )

    if verdict == "UNVERIFIABLE":
        st.markdown(
            '<div class="insufficient-evidence">Yetarli dalil yo‘q</div>',
            unsafe_allow_html=True,
        )
    else:
        try:
            confidence = max(0.0, min(1.0, float(result.get("confidence", 0))))
        except (TypeError, ValueError):
            confidence = 0.0
        confidence_percent = round(confidence * 100)
        confidence_class = verdict_class.replace("verdict-", "confidence-")
        st.markdown(
            f'<progress class="confidence-bar {confidence_class}" '
            f'value="{confidence_percent}" max="100"></progress>'
            f'<div class="confidence-label">Ishonch {confidence_percent}%</div>',
            unsafe_allow_html=True,
        )

    if reasoning:
        st.markdown(
            f'<div class="reasoning-copy">{reasoning}</div>',
            unsafe_allow_html=True,
        )

    quote_found, source_id_found, verdict_matches = _check_protection(
        evidence, sources, result
    )
    check_rows = (
        ("Iqtibos manba matnida topildi", quote_found),
        ("Manba raqami mavjud", source_id_found),
        ("Xulosa dalilga mos", verdict_matches),
    )
    rows = "".join(
        f'<li class="{"protection-ok" if passed else "protection-fail"}">'
        f'{ "✓" if passed else "✗" } {_escape(label)}</li>'
        for label, passed in check_rows
    )
    st.markdown(
        f'<div class="panel-kicker">Himoya tekshiruvi</div>'
        f'<ul class="protection-list">{rows}</ul>',
        unsafe_allow_html=True,
    )


def _safe_http_url(url: str) -> str | None:
    """Havola HTTP yoki HTTPS bo‘lsa, uni qaytaradi."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return None
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return None
    return url


def _render_source_panel(
    result: dict[str, Any],
    evidence: list[dict[str, Any]],
    sources: list[dict[str, Any]],
    claim_index: int,
) -> None:
    """Manbalarni tanlash va iqtiboslarni matn ichida ajratib ko‘rsatadi."""
    st.markdown(
        '<div class="panel-kicker">Manba matni, iqtibos ajratilgan</div>',
        unsafe_allow_html=True,
    )
    if not sources:
        st.markdown(
            '<div class="source-empty">Ushbu da’vo uchun manba topilmadi.</div>',
            unsafe_allow_html=True,
        )
        return

    selected_index = st.radio(
        "Manbalar",
        options=list(range(len(sources))),
        format_func=lambda source_index: (
            f"[{sources[source_index].get('id', '?')}] "
            f"{sources[source_index].get('title') or 'Manba'}"
        ),
        horizontal=True,
        label_visibility="collapsed",
        key=f"source-tabs-{claim_index}",
    )
    source = sources[selected_index]
    source_id = str(source.get("id", ""))
    source_evidence = [
        item for item in evidence if str(item.get("source_id")) == source_id
    ]
    quotes = [
        str(item.get("quote", ""))
        for item in source_evidence
        if str(item.get("quote", "")).strip()
    ]
    has_contradiction = any(
        str(item.get("stance", "")).lower() == "contradicts"
        for item in source_evidence
    )

    title = str(source.get("title") or "Manba sarlavhasi berilmagan")
    url = str(source.get("url", ""))
    safe_url = _safe_http_url(url)
    if safe_url:
        title_html = (
            f'<a class="source-name" href="{_escape(safe_url)}" '
            'target="_blank" rel="noopener noreferrer">'
            f"{_escape(title)}</a>"
        )
    else:
        title_html = f'<span class="source-name">{_escape(title)}</span>'
    stance_html = (
        '<span class="stance-badge">zid</span>' if has_contradiction else ""
    )
    source_url_html = (
        f'<div class="source-url">{_escape(url)}</div>' if url else ""
    )
    content = str(source.get("content", ""))

    st.markdown(
        f'<div class="source-heading"><div>{title_html}{source_url_html}</div>'
        f"{stance_html}</div>"
        f'<div class="source-copy">{_render_source_copy(content, quotes)}</div>',
        unsafe_allow_html=True,
    )
    if safe_url:
        st.markdown(
            f'<a class="full-source-link" href="{_escape(safe_url)}" '
            'target="_blank" rel="noopener noreferrer">'
            "To‘liq manbani ochish</a>",
            unsafe_allow_html=True,
        )


def _render_result_card(result: dict[str, Any], index: int) -> None:
    """Bitta da’vo uchun ogohlantirish va ikki ustunli natija kartasini chiqaradi."""
    evidence = [
        item for item in result.get("evidence", []) if isinstance(item, dict)
    ]
    sources = [
        item for item in result.get("sources", []) if isinstance(item, dict)
    ]

    with st.container(key=f"result-card-{index}"):
        if result.get("hallucination_flag"):
            original = str(result.get("original_verdict", "UNVERIFIABLE"))
            original_label = VERDICT_UZ.get(original, original)
            st.markdown(
                '<div class="hallucination-warning">'
                "Iqtibos manbada topilmadi. Xulosa tasdiqlanmagan sifatida belgilandi."
                f'<span class="original-verdict">Model dastlab: '
                f"{_escape(original_label)} degan edi</span></div>",
                unsafe_allow_html=True,
            )

        with st.container(key=f"result-layout-{index}"):
            claim_column, source_column = st.columns([5, 6], gap="small")
            with claim_column:
                with st.container(key=f"claim-panel-{index}"):
                    _render_claim_panel(result, evidence, sources)
            with source_column:
                with st.container(key=f"source-panel-{index}"):
                    _render_source_panel(result, evidence, sources, index)


def _render_report(report: dict[str, Any]) -> None:
    """Umumiy hisob, da’vo kartalari va JSON faylini ko‘rsatadi."""
    claims_value = report.get("claims", [])
    claims = claims_value if isinstance(claims_value, list) else []
    true_count = sum(
        isinstance(item, dict) and item.get("verdict") == "TRUE" for item in claims
    )
    false_count = sum(
        isinstance(item, dict) and item.get("verdict") == "FALSE" for item in claims
    )
    partial_count = sum(
        isinstance(item, dict) and item.get("verdict") == "PARTIAL"
        for item in claims
    )
    unclear_count = sum(
        isinstance(item, dict) and item.get("verdict") == "UNVERIFIABLE"
        for item in claims
    )

    st.subheader("Umumiy hisob")
    with st.container(key="summary-panel"):
        metrics = st.columns(4)
        metrics[0].metric("Da’volar", len(claims))
        metrics[1].metric("To‘g‘ri", true_count)
        metrics[2].metric("Noto‘g‘ri", false_count)
        metrics[3].metric(
            "Qisman / aniqlanmadi",
            f"{partial_count} / {unclear_count}",
        )

    for index, result in enumerate(claims, start=1):
        if isinstance(result, dict):
            _render_result_card(result, index)

    st.download_button(
        "JSON hisobotni yuklab olish",
        data=json.dumps(report, ensure_ascii=False, indent=2),
        file_name="fact-check-report.json",
        mime="application/json",
        key="download-report",
    )


if "claim_text" not in st.session_state:
    st.session_state["claim_text"] = ""
if "fact_check_report" not in st.session_state:
    st.session_state["fact_check_report"] = None
if "checked_at" not in st.session_state:
    st.session_state["checked_at"] = None

st.title("AI Fact Checker")
st.write(
    "Da'voni manbalar bilan solishtiring, har bir xulosa iqtibos bilan beriladi."
)

with st.container(key="input-panel"):
    with st.form("fact_check_form", border=False):
        claim_text = st.text_area(
            "Tekshiriladigan matn",
            key="claim_text",
            height=170,
            placeholder="Tekshirmoqchi bo‘lgan xabar yoki da’voni kiriting...",
        )
        uploaded_file = st.file_uploader(
            "TXT fayl (ixtiyoriy)",
            type=["txt"],
            help="Fayl tanlansa, uning mazmuni tekshiriladi.",
        )
        submitted = st.form_submit_button(
            "Manbalar bilan tekshirish",
            type="primary",
            use_container_width=True,
        )

if submitted:
    st.session_state["fact_check_report"] = None
    st.session_state["checked_at"] = None
    file_error = False
    if uploaded_file is not None:
        try:
            text = uploaded_file.getvalue().decode("utf-8-sig")
        except UnicodeDecodeError:
            text = ""
            file_error = True
            st.error("TXT fayl UTF-8 kodirovkasida bo‘lishi kerak.")
    else:
        text = claim_text

    if not file_error:
        if not text.strip():
            st.error("Avval matn kiriting yoki fayl tanlang")
        else:
            missing_keys = [
                key
                for key, value in (
                    ("GEMINI_API_KEY", GEMINI_API_KEY),
                    ("TAVILY_API_KEY", TAVILY_API_KEY),
                )
                if not value
            ]
            if missing_keys:
                st.error(f"{', '.join(missing_keys)} topilmadi. .env faylini tekshiring.")
            else:
                try:
                    with st.status(
                        "Tekshiruv bajarilmoqda", expanded=True
                    ) as process:
                        for step_number, step in enumerate(_PROCESS_STEPS, start=1):
                            process.write(f"{step_number}. {step}")
                        try:
                            report = check_text(text)
                        except (
                            RuntimeError,
                            ValueError,
                            OSError,
                            GeminiAPIError,
                        ):
                            process.update(
                                label="Tekshiruv xato bilan tugadi",
                                state="error",
                                expanded=True,
                            )
                            raise
                        process.update(
                            label="Tekshiruv yakunlandi",
                            state="complete",
                            expanded=False,
                        )
                except (RuntimeError, ValueError, OSError, GeminiAPIError) as exc:
                    st.error(f"Tekshiruv amalga oshmadi: {exc}")
                else:
                    st.session_state["fact_check_report"] = report
                    st.session_state["checked_at"] = (
                        datetime.now()
                        .astimezone()
                        .strftime("%Y-%m-%d %H:%M")
                    )

if st.session_state["fact_check_report"] is not None:
    _render_report(st.session_state["fact_check_report"])

st.markdown(
    f'<div class="footer-warning">{_escape(_FOOTER_WARNING)}</div>',
    unsafe_allow_html=True,
)

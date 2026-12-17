"""AI Fact Checker veb sahifasi uchun uslublar."""

import streamlit as st

UI_STYLES = """
<style>
:root {
  color-scheme: dark;
  --page: #0f1b2d;
  --panel: #16263d;
  --border: #26395a;
  --text: #e8edf5;
  --muted: #8ea2c0;
  --highlight: #ffc857;
  --highlight-text: #1c1500;
  --true-bg: #16452f;
  --true-text: #7ee0a8;
  --false-bg: #4a1c24;
  --false-text: #ff9aa8;
  --partial-bg: #4a3510;
  --partial-text: #ffc857;
  --unknown-bg: #26395a;
  --unknown-text: #c3cddd;
}

html, body, .stApp {
  background: var(--page) !important;
  color: var(--text) !important;
  font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
  line-height: 1.7 !important;
}

.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background: var(--page) !important;
  color: var(--text) !important;
  overflow-x: hidden !important;
}

header[data-testid="stHeader"], footer, #MainMenu, [data-testid="stToolbar"] {
  display: none !important;
  height: 0 !important;
  visibility: hidden !important;
}

[data-testid="stMainBlockContainer"] {
  max-width: 1240px;
  padding: 22px 24px 26px !important;
}

h1, h2, h3, h4, p, label, [data-testid="stCaptionContainer"] {
  color: var(--text);
}

[data-testid="stCaptionContainer"], .panel-kicker, .source-url, .confidence-label {
  color: var(--muted) !important;
}

div[class*="st-key-input-panel"],
div[class*="st-key-summary-panel"],
div[class*="st-key-claim-panel-"],
div[class*="st-key-source-panel-"] {
  box-sizing: border-box !important;
  min-width: 0 !important;
  overflow: hidden !important;
  padding: 18px !important;
  background: var(--panel) !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
}

div[class*="st-key-summary-panel"] {
  padding-top: 7px !important;
  padding-bottom: 7px !important;
  margin-bottom: 14px !important;
}

div[class*="st-key-result-layout-"] {
  min-width: 0 !important;
  margin-bottom: 14px !important;
}

div[class*="st-key-result-layout-"] [data-testid="stHorizontalBlock"] {
  display: grid !important;
  grid-template-columns: minmax(0, 5fr) minmax(0, 6fr) !important;
  gap: 12px !important;
  min-width: 0 !important;
}

div[class*="st-key-result-layout-"] [data-testid="column"] {
  width: auto !important;
  min-width: 0 !important;
  flex: initial !important;
}

div[class*="st-key-claim-panel-"],
div[class*="st-key-source-panel-"] {
  height: 100% !important;
}

textarea, input:not([type="radio"]):not([type="file"]) {
  color: var(--text) !important;
  background: #101f34 !important;
  border-color: var(--border) !important;
  border-radius: 7px !important;
}

textarea {
  line-height: 1.7 !important;
}

textarea::placeholder, input::placeholder {
  color: var(--muted) !important;
  opacity: 1 !important;
}

button[kind^="primary"], button[kind^="primary"] * {
  color: var(--highlight-text) !important;
}

button[kind^="primary"] {
  min-height: 48px !important;
  background: var(--highlight) !important;
  border: 1px solid var(--highlight) !important;
  border-radius: 8px !important;
  font-weight: 700 !important;
}

button[kind^="primary"]:hover {
  background: #ffd475 !important;
  border-color: #ffd475 !important;
}

div[class*="st-key-download-report"] button {
  color: var(--text) !important;
  background: transparent !important;
  border: 1px solid var(--border) !important;
  border-radius: 8px !important;
}

div[class*="st-key-source-tabs-"] [role="radiogroup"] {
  flex-wrap: wrap !important;
  gap: 6px !important;
}

div[class*="st-key-source-tabs-"] [role="radiogroup"] label {
  padding: 2px 9px !important;
  color: var(--muted) !important;
  background: transparent !important;
  border: 1px solid var(--border) !important;
  border-radius: 6px !important;
}

div[class*="st-key-source-tabs-"] [role="radiogroup"] label:has(input:checked) {
  color: var(--text) !important;
  background: var(--border) !important;
}

button:focus-visible, a:focus-visible, input:focus-visible,
textarea:focus-visible, [role="radio"]:focus-visible,
[role="tab"]:focus-visible, label:focus-within {
  outline: 2px solid var(--highlight) !important;
  outline-offset: 2px !important;
}

.panel-kicker {
  margin: 0 0 8px;
  color: var(--muted);
  font-size: 13px;
  font-weight: 500;
}

.claim-copy {
  margin: 0 0 12px;
  color: var(--text);
  font-size: 21px;
  font-weight: 700;
  line-height: 1.45;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.verdict-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 700;
  line-height: 1.7;
}

.verdict-true { color: var(--true-text); background: var(--true-bg); }
.verdict-false { color: var(--false-text); background: var(--false-bg); }
.verdict-partial { color: var(--partial-text); background: var(--partial-bg); }
.verdict-unknown { color: var(--unknown-text); background: var(--unknown-bg); }

.confidence-bar {
  display: block;
  width: 100%;
  height: 6px;
  margin: 14px 0 3px;
  overflow: hidden;
  appearance: none;
  border: 0;
  border-radius: 999px;
  background: var(--border);
}

.confidence-bar::-webkit-progress-bar {
  border-radius: 999px;
  background: var(--border);
}

.confidence-true::-webkit-progress-value { background: var(--true-text); }
.confidence-false::-webkit-progress-value { background: var(--false-text); }
.confidence-partial::-webkit-progress-value { background: var(--highlight); }
.confidence-unknown::-webkit-progress-value { background: var(--unknown-text); }
.confidence-true::-moz-progress-bar { background: var(--true-text); }
.confidence-false::-moz-progress-bar { background: var(--false-text); }
.confidence-partial::-moz-progress-bar { background: var(--highlight); }
.confidence-unknown::-moz-progress-bar { background: var(--unknown-text); }

.confidence-label {
  margin: 0 0 12px;
  color: var(--muted);
  font-size: 13px;
}

.insufficient-evidence {
  margin: 14px 0 12px;
  color: var(--muted);
  font-size: 13px;
}

.reasoning-copy {
  margin: 12px 0;
  color: var(--text);
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.protection-list {
  display: grid;
  gap: 3px;
  margin: 12px 0 0;
  padding: 0;
  list-style: none;
  font-size: 13px;
}

.protection-ok { color: var(--true-text); }
.protection-fail { color: var(--false-text); }

.hallucination-warning {
  margin: 0 0 12px;
  padding: 10px 14px;
  color: var(--partial-text);
  background: var(--partial-bg);
  border-left: 3px solid var(--highlight);
  border-radius: 7px;
}

.original-verdict {
  display: block;
  margin-top: 3px;
  color: var(--muted);
  font-size: 12px;
}

.source-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin: 3px 0 12px;
}

.source-name {
  color: var(--text);
  font-size: 14px;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.source-name:hover, .full-source-link:hover {
  color: var(--highlight);
}

.source-url {
  margin-top: 2px;
  color: var(--muted);
  font-size: 12px;
  overflow-wrap: anywhere;
}

.source-copy {
  color: var(--text);
  font-family: Georgia, "Times New Roman", serif;
  font-size: 15px;
  line-height: 1.7;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.source-copy mark {
  padding: 1px 2px;
  color: #1c1500;
  background: #ffc857;
  border-radius: 3px;
}

.stance-badge {
  flex: 0 0 auto;
  padding: 1px 7px;
  color: var(--false-text);
  background: var(--false-bg);
  border-radius: 999px;
  font-size: 11px;
}

.full-source-link {
  display: inline-block;
  margin-top: 12px;
  color: var(--highlight);
  font-size: 13px;
  text-decoration: underline;
  overflow-wrap: anywhere;
}

.source-empty {
  color: var(--muted);
  font-size: 14px;
}

.footer-warning {
  margin-top: 20px;
  padding-top: 12px;
  color: var(--muted);
  border-top: 1px solid var(--border);
  font-size: 13px;
  line-height: 1.7;
}

@media (max-width: 700px) {
  [data-testid="stMainBlockContainer"] {
    padding: 14px 12px 18px !important;
  }

  div[class*="st-key-result-layout-"] [data-testid="stHorizontalBlock"] {
    grid-template-columns: minmax(0, 1fr) !important;
  }

  div[class*="st-key-result-layout-"] [data-testid="column"] {
    width: 100% !important;
    min-width: 0 !important;
  }

}
</style>
"""


def load_ui_styles() -> None:
    """Sahifaning maxsus CSS uslublarini Streamlit orqali yuklaydi."""
    st.markdown(UI_STYLES, unsafe_allow_html=True)

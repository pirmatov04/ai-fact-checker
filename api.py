"""HTML mijozlari uchun AI Fact Checker backend API."""

import hmac
import os
import threading
import time
from collections import defaultdict, deque
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from google.genai.errors import APIError as GeminiAPIError
from pydantic import BaseModel, Field

from app.config import GEMINI_API_KEY, TAVILY_API_KEY
from app.pipeline import check_text

ACCESS_CODE = os.getenv("FACT_CHECKER_ACCESS_CODE", "")
RATE_LIMIT_REQUESTS = 20
RATE_LIMIT_WINDOW_SECONDS = 60 * 60
MAX_TEXT_LENGTH = 20_000
MIN_ACCESS_CODE_LENGTH = 16
_request_times: dict[str, deque[float]] = defaultdict(deque)
_request_times_lock = threading.Lock()

app = FastAPI(title="AI Fact Checker API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Access-Code"],
    allow_credentials=False,
)


class CheckRequest(BaseModel):
    """Tekshiruv uchun HTML mijozidan keladigan matn."""

    text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)


def _client_key(request: Request) -> str:
    """So‘rovlar limitini mijoz manzili bo‘yicha hisoblaydi."""
    forwarded_for = request.headers.get("x-forwarded-for", "")
    if forwarded_for:
        return forwarded_for.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def _enforce_rate_limit(client_key: str) -> None:
    """Bir mijozning soatlik tekshiruvlar sonini cheklaydi."""
    now = time.monotonic()
    cutoff = now - RATE_LIMIT_WINDOW_SECONDS
    with _request_times_lock:
        requests = _request_times[client_key]
        while requests and requests[0] <= cutoff:
            requests.popleft()
        if len(requests) >= RATE_LIMIT_REQUESTS:
            retry_after = max(
                1,
                int(RATE_LIMIT_WINDOW_SECONDS - (now - requests[0])),
            )
            raise HTTPException(
                status_code=429,
                detail="So‘rovlar limiti tugadi. Keyinroq qayta urinib ko‘ring.",
                headers={"Retry-After": str(retry_after)},
            )
        requests.append(now)


@app.get("/health")
def health() -> dict[str, str]:
    """Hosting platformasi uchun xizmat holatini qaytaradi."""
    return {"status": "ok"}


@app.post("/api/check")
def check(
    request: CheckRequest,
    http_request: Request,
    x_access_code: str = Header(default="", alias="X-Access-Code"),
) -> dict[str, Any]:
    """Kirish kodi tekshirilgach, mavjud fakt tekshirish pipeline'ini chaqiradi."""
    if len(ACCESS_CODE) < MIN_ACCESS_CODE_LENGTH:
        raise HTTPException(
            status_code=503,
            detail="Backendda kamida 16 belgili kirish kodi sozlanishi kerak.",
        )
    if not hmac.compare_digest(x_access_code, ACCESS_CODE):
        raise HTTPException(status_code=401, detail="Kirish kodi noto‘g‘ri.")
    if not request.text.strip():
        raise HTTPException(status_code=422, detail="Tekshiriladigan matn bo‘sh.")

    missing_keys = [
        key
        for key, value in (
            ("GEMINI_API_KEY", GEMINI_API_KEY),
            ("TAVILY_API_KEY", TAVILY_API_KEY),
        )
        if not value
    ]
    if missing_keys:
        raise HTTPException(
            status_code=503,
            detail=f"Backend kalitlari sozlanmagan: {', '.join(missing_keys)}.",
        )

    _enforce_rate_limit(_client_key(http_request))
    try:
        return check_text(request.text)
    except GeminiAPIError as exc:
        raise HTTPException(
            status_code=502,
            detail="Gemini xizmati hozir so‘rovni bajara olmadi.",
        ) from exc
    except (RuntimeError, ValueError, OSError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

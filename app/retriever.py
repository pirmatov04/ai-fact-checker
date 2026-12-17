"""Tavily orqali faqat ishonchli domenlardan manba izlash."""

from typing import Any
from urllib.parse import urlparse

from requests import RequestException
from tavily import (
    BadRequestError,
    InvalidAPIKeyError,
    TavilyClient,
    UsageLimitExceededError,
)

from app.config import MAX_SOURCES, TRUSTED_DOMAINS, TAVILY_API_KEY


def retrieve_sources(claim: str) -> list[dict[str, Any]]:
    """Da'vo uchun ishonchli domenlardagi manbalarni topib, id bilan qaytaradi."""
    if not TAVILY_API_KEY:
        raise RuntimeError(
            "TAVILY_API_KEY topilmadi. .env fayliga Tavily API kalitini kiriting."
        )
    client = TavilyClient(api_key=TAVILY_API_KEY)
    try:
        response = client.search(
            query=claim,
            max_results=MAX_SOURCES,
            include_domains=TRUSTED_DOMAINS,
            include_domains_mode="restrict",
            search_depth="basic",
        )
    except (
        BadRequestError,
        InvalidAPIKeyError,
        UsageLimitExceededError,
        RequestException,
    ) as exc:
        raise RuntimeError(f"Tavily qidiruvi bajarilmadi: {exc}") from exc

    sources: list[dict[str, Any]] = []
    for result in response.get("results", []):
        url = str(result.get("url", ""))
        hostname = (urlparse(url).hostname or "").lower().rstrip(".")
        trusted = any(
            hostname == domain or hostname.endswith(f".{domain}")
            for domain in TRUSTED_DOMAINS
        )
        if not url or not trusted:
            continue
        sources.append(
            {
                "id": len(sources) + 1,
                "title": str(result.get("title", "")),
                "url": url,
                "content": str(result.get("content", "")),
            }
        )
        if len(sources) == MAX_SOURCES:
            break
    return sources

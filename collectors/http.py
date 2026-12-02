"""Polite HTTP: retries with exponential backoff on 429/5xx, honours Retry-After,
and caches raw responses to disk in dev so re-runs don't hit sources again."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from collectors.config import get_settings

USER_AGENT = "ReceiptsBot/0.1 (+evidence research; respects rate limits)"
RETRY_STATUSES = {429, 500, 502, 503, 504}


class RetryableHTTPError(Exception):
    def __init__(self, response: httpx.Response):
        super().__init__(f"{response.status_code} for {response.request.url}")
        self.response = response


def _is_retryable(exc: BaseException) -> bool:
    return isinstance(exc, (RetryableHTTPError, httpx.TransportError))


class HttpClient:
    def __init__(self, cache_dir: str | None = None, use_cache: bool = True, timeout: float = 20):
        self.cache_dir = Path(cache_dir or get_settings().http_cache_dir)
        self.use_cache = use_cache
        self.client = httpx.Client(
            timeout=timeout, headers={"User-Agent": USER_AGENT}, follow_redirects=True
        )

    def _cache_path(self, url: str) -> Path:
        return self.cache_dir / (hashlib.sha256(url.encode()).hexdigest() + ".body")

    @retry(
        retry=retry_if_exception(_is_retryable),
        wait=wait_exponential(multiplier=1, min=1, max=60),
        stop=stop_after_attempt(5),
        reraise=True,
    )
    def _get(self, url: str, headers: dict[str, str] | None) -> httpx.Response:
        resp = self.client.get(url, headers=headers)
        if resp.status_code in RETRY_STATUSES:
            retry_after = resp.headers.get("Retry-After")
            if retry_after and retry_after.isdigit():
                time.sleep(min(int(retry_after), 120))
            raise RetryableHTTPError(resp)
        resp.raise_for_status()
        return resp

    def get_text(self, url: str, headers: dict[str, str] | None = None) -> str:
        path = self._cache_path(url)
        if self.use_cache and path.exists():
            return path.read_text()
        text = self._get(url, headers).text
        if self.use_cache:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        return text

    def get_json(self, url: str, headers: dict[str, str] | None = None) -> Any:
        return json.loads(self.get_text(url, headers))

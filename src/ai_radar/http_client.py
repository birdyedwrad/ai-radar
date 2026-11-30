"""Stdlib HTTP client with gzip/deflate decompression and transient retry."""

from __future__ import annotations

import gzip
import json
import re
import time
from typing import Any
import urllib.error
import urllib.request
import zlib

DEFAULT_USER_AGENT = "ai-radar/0.1 (+https://github.com/local/ai-radar)"
AIHOT_USER_AGENT = "aihot-skill/2.0.0 (+https://aihot.news/aihot-skill/)"

_NON_RETRYABLE_STATUSES = frozenset({400, 401, 403, 404, 406})
_CHARSET_RE = re.compile(r"charset=([^\s;]+)", re.IGNORECASE)


def _merge_headers(
    defaults: dict[str, str],
    overrides: dict[str, str] | None,
) -> dict[str, str]:
    merged: dict[str, str] = {}
    lower_to_key: dict[str, str] = {}

    for key, value in defaults.items():
        merged[key] = value
        lower_to_key[key.lower()] = key

    if overrides:
        for key, value in overrides.items():
            existing_key = lower_to_key.get(key.lower())
            if existing_key is not None and existing_key != key:
                del merged[existing_key]
            merged[key] = value
            lower_to_key[key.lower()] = key

    return merged


def _header_get(headers: dict[str, str], name: str) -> str:
    target = name.lower()
    for key, value in headers.items():
        if key.lower() == target:
            return value
    return ""


def _decompress_payload(raw: bytes, resp_headers: dict[str, str]) -> bytes:
    encoding = _header_get(resp_headers, "Content-Encoding").lower()
    if "gzip" in encoding or raw.startswith(b"\x1f\x8b"):
        return gzip.decompress(raw)
    if "deflate" in encoding:
        try:
            return zlib.decompress(raw)
        except zlib.error:
            return zlib.decompress(raw, -zlib.MAX_WBITS)
    return raw


def _request_bytes(
    url: str,
    *,
    method: str = "GET",
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 2,
) -> tuple[bytes, dict[str, str]]:
    merged_headers = _merge_headers(
        {
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept-Encoding": "gzip, deflate",
            "Accept": "*/*",
        },
        headers,
    )

    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=merged_headers, method=method)
        retry_delay: float | None = None
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                resp_headers = {k: v for k, v in resp.headers.items()}
                return _decompress_payload(raw, resp_headers), resp_headers
        except urllib.error.HTTPError as exc:
            if exc.code in _NON_RETRYABLE_STATUSES or (400 <= exc.code < 500 and exc.code != 429):
                raise
            last_exc = exc
            if exc.code == 429:
                retry_after = ""
                if exc.headers is not None:
                    retry_after = str(exc.headers.get("Retry-After") or "").strip()
                if retry_after.isdigit():
                    retry_delay = max(1.0, min(float(retry_after), 15.0))
                else:
                    retry_delay = max(2.0, 2.0 * (2**attempt))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_exc = exc

        if attempt < retries:
            time.sleep(retry_delay if retry_delay is not None else 0.8 * (2**attempt))

    assert last_exc is not None
    raise last_exc


def fetch_bytes(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 2,
) -> tuple[bytes, dict[str, str]]:
    """Fetch URL content as raw decompressed bytes alongside response headers."""
    return _request_bytes(
        url,
        method="GET",
        data=None,
        headers=headers,
        timeout=timeout,
        retries=retries,
    )


def fetch_text(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 2,
    encoding: str | None = None,
) -> str:
    """Fetch URL content decoded to text."""
    raw, resp_headers = fetch_bytes(url, headers=headers, timeout=timeout, retries=retries)
    charset = encoding
    if not charset:
        content_type = _header_get(resp_headers, "Content-Type")
        match = _CHARSET_RE.search(content_type)
        if match:
            charset = match.group(1).strip("\"'")
    charset = charset or "utf-8"
    try:
        return raw.decode(charset, errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


def fetch_json(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 2,
) -> Any:
    """Fetch URL content and parse JSON."""
    req_headers = _merge_headers({"Accept": "application/json"}, headers)
    text = fetch_text(url, headers=req_headers, timeout=timeout, retries=retries)
    return json.loads(text)


def post_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str] | None = None,
    timeout: int = 90,
    retries: int = 2,
) -> Any:
    """POST a JSON payload and parse the JSON response."""
    req_headers = _merge_headers(
        {
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        headers,
    )
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    raw, _ = _request_bytes(
        url,
        method="POST",
        data=body,
        headers=req_headers,
        timeout=timeout,
        retries=retries,
    )
    return json.loads(raw.decode("utf-8", errors="replace"))

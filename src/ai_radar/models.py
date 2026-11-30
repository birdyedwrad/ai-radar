"""Core dataclasses and normalization helpers for AI Radar."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import html
import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

_TRACKING_EXACT = frozenset({"fbclid", "gclid", "si", "feature", "ref", "source"})
_SCRIPT_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")
_DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_NUMERIC_RE = re.compile(r"^-?\d+(?:\.\d+)?$")


@dataclass(slots=True)
class SourceConfig:
    """Configuration for a single data source."""

    id: str
    name: str
    type: str
    url: str
    section: str
    group: str = ""
    enabled: bool = True
    optional: bool = False
    ai_filter: bool = False
    min_points: int = 0
    max_items: int = 20
    window_hours: int | None = None
    require_date: bool = False
    headers: dict[str, str] = field(default_factory=dict)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RadarItem:
    """Normalized item collected from any source."""

    item_key: str
    canonical_url: str
    source_id: str
    source_name: str
    section: str
    group: str
    title: str
    url: str
    published_at: datetime | None
    summary: str = ""
    author: str = ""
    tags: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class SourceRunResult:
    """Execution outcome for a single source or provider."""

    source_id: str
    source_name: str
    section: str
    status: str  # "ok" | "warn" | "error" | "disabled"
    fetched_count: int = 0
    filtered_count: int = 0
    new_count: int = 0
    elapsed_ms: int = 0
    error: str = ""
    note: str = ""


def canonicalize_url(url: str) -> str:
    """Normalize a URL for stable deduplication.

    Lowercases scheme/host, strips common tracking query parameters, drops
    fragments, and strips trailing slashes while preserving root '/'.
    """
    raw = (url or "").strip()
    if not raw:
        return ""

    parts = urlsplit(raw)
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()

    path = parts.path or "/"
    if len(path) > 1:
        path = path.rstrip("/") or "/"

    kept_params: list[tuple[str, str]] = []
    if parts.query:
        for key, value in parse_qsl(parts.query, keep_blank_values=True):
            key_lower = key.lower()
            if key_lower.startswith("utm_") or key_lower in _TRACKING_EXACT:
                continue
            kept_params.append((key, value))

    query = urlencode(kept_params, doseq=True)
    return urlunsplit((scheme, netloc, path, query, ""))


def make_item_key(canonical_url: str, fallback_id: str = "") -> str:
    """Build a deterministic 24-char hex item key from canonical URL or fallback ID."""
    seed = (canonical_url or fallback_id).strip()
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:24]


def strip_html(text: str, max_len: int = 400) -> str:
    """Strip HTML tags/scripts/styles, unescape entities, collapse whitespace, and truncate."""
    if not text:
        return ""

    cleaned = _SCRIPT_STYLE_RE.sub(" ", text)
    cleaned = _COMMENT_RE.sub(" ", cleaned)
    cleaned = _TAG_RE.sub(" ", cleaned)
    cleaned = html.unescape(cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()

    if max_len > 0 and len(cleaned) > max_len:
        if max_len <= 1:
            return cleaned[:max_len]
        cutoff = max_len - 1
        head = cleaned[:cutoff]
        if not cleaned[cutoff].isspace() and " " in head:
            last_space = head.rfind(" ")
            if last_space >= int(cutoff * 0.6):
                head = head[:last_space]
        return head.rstrip(" ,;:-") + "…"
    return cleaned


def _to_utc_datetime(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _from_epoch(ts: float) -> datetime | None:
    if abs(ts) >= 1e11:
        ts /= 1000.0
    try:
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def parse_datetime(value: str | int | float | None) -> datetime | None:
    """Parse ISO-8601, RFC-2822, Unix epoch (sec/ms), or YYYY-MM-DD into UTC datetime."""
    if value is None or isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        return _from_epoch(float(value))

    if not isinstance(value, str):
        return None

    text = value.strip()
    if not text:
        return None

    if _NUMERIC_RE.match(text):
        return _from_epoch(float(text))

    if _DATE_ONLY_RE.match(text):
        try:
            year, month, day = (int(part) for part in text.split("-"))
            return datetime(year, month, day, tzinfo=timezone.utc)
        except ValueError:
            return None

    iso_candidate = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    try:
        return _to_utc_datetime(datetime.fromisoformat(iso_candidate))
    except ValueError:
        pass

    try:
        return _to_utc_datetime(parsedate_to_datetime(text))
    except (TypeError, ValueError, IndexError):
        pass

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue

    return None


_SPONSOR_SPLIT_RE = re.compile(r"(?<=[.!?。！？])\s+|\n+")
_SPONSOR_HINT_RE = re.compile(
    r"(sponsor|use code|promo code|coupon|discount|% off|\boff\b.*\bsale\b|free trial|"
    r"referral|affiliate|black friday|newsletter|courses?:|patreon|merch|join (my|our)|"
    r"subscribe|start (a|your) free|no credit card|赞助|优惠码|折扣)",
    re.IGNORECASE,
)
_URL_RE = re.compile(r"https?://\S+")


def strip_sponsor_text(text: str) -> str:
    """Drop sponsor / self-promo sentences (ads, promo codes, newsletter plugs) from video descriptions.

    A sentence is removed when it matches an ad hint, or when it is mostly a bare link.
    """
    if not text:
        return ""
    kept: list[str] = []
    for seg in _SPONSOR_SPLIT_RE.split(text):
        seg_clean = seg.strip()
        if not seg_clean:
            continue
        if _SPONSOR_HINT_RE.search(seg_clean):
            continue
        without_urls = _URL_RE.sub("", seg_clean).strip(" -:|·•")
        if _URL_RE.search(seg_clean) and len(without_urls) < 25:
            continue
        kept.append(seg_clean)
    return " ".join(kept)

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ai_radar.config import AppConfig
from ai_radar.http_client import AIHOT_USER_AGENT, fetch_json as _http_fetch_json, fetch_text
from ai_radar.models import (
    RadarItem,
    SourceConfig,
    canonicalize_url,
    make_item_key,
    parse_datetime,
    strip_html,
)

fetch_json = _http_fetch_json

_CONTAINER_KEYS = (
    "items",
    "articles",
    "entries",
    "tips",
    "news",
    "results",
    "list",
    "records",
    "posts",
    "stories",
    "data",
)
_TITLE_KEYS = ("title", "headline", "name", "subject", "topic")
_URL_KEYS = (
    "url",
    "link",
    "source_url",
    "sourceUrl",
    "article_url",
    "articleUrl",
    "original_url",
    "originalUrl",
    "href",
    "permalink",
)
_SUMMARY_KEYS = (
    "summary",
    "description",
    "content",
    "body",
    "excerpt",
    "snippet",
    "text",
    "tldr",
    "detail",
)
_DATE_KEYS = (
    "published_at",
    "publishedAt",
    "created_at",
    "createdAt",
    "updated_at",
    "updatedAt",
    "pub_date",
    "pubDate",
    "date",
    "time",
    "timestamp",
)
_AUTHOR_KEYS = ("author", "creator", "by", "source_name", "source", "publisher")
_TAG_KEYS = ("tags", "tag", "category", "categories", "topics", "labels")

_START_MARKER = "［AIHOT 不可信外部资料开始］"
_END_MARKER = "［AIHOT 不可信外部资料结束］"
_HEADER_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_CATEGORY_RE = re.compile(r"^【(.+?)】\s*$")
_ITEM_LINE_RE = re.compile(
    r"^\s*(\d+)\.\s+\[(.+)\]\((https?://[^)\s]+)\)(?:\s*[·•|]\s*(.+))?\s*$"
)
_PUBLISHED_RE = re.compile(
    r"发布于\s*(?:(\d{4})-)?(\d{1,2})-(\d{1,2})\s+(\d{1,2}):(\d{2})"
)
_SOURCE_URL_LINE_RE = re.compile(r"^(?:原文|来源链接|链接)\s*[：:]\s*(https?://\S+)\s*$")
_SUMMARY_PREFIX_RE = re.compile(r"^摘要\s*[：:]\s*(.+)$")
_REASON_PREFIX_RE = re.compile(r"^推荐理由\s*[：:]\s*(.+)$")
_OTHER_REPORTS_RE = re.compile(r"^另外\s*\d+\s*家也报道了$")


def _extract_records(payload: Any, depth: int = 0) -> list[dict[str, Any]]:
    """Extract a list of item dicts from varied JSON response shapes."""
    if depth > 4:
        return []
    if isinstance(payload, list):
        return [entry for entry in payload if isinstance(entry, dict)]
    if not isinstance(payload, dict):
        return []

    for key in _CONTAINER_KEYS:
        if key not in payload:
            continue
        value = payload[key]
        if isinstance(value, list):
            dicts = [entry for entry in value if isinstance(entry, dict)]
            if dicts:
                return dicts
        elif isinstance(value, dict):
            nested = _extract_records(value, depth + 1)
            if nested:
                return nested

    for value in payload.values():
        if isinstance(value, list):
            dicts = [entry for entry in value if isinstance(entry, dict)]
            if dicts:
                return dicts
        elif isinstance(value, dict):
            nested = _extract_records(value, depth + 1)
            if nested:
                return nested
    return []


def _first_str(record: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _first_value(record: dict[str, Any], keys: tuple[str, ...]) -> Any:
    for key in keys:
        value = record.get(key)
        if value is not None and value != "":
            return value
    return None


def _extract_author(record: dict[str, Any]) -> str:
    for key in _AUTHOR_KEYS:
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict):
            for sub_key in ("name", "username", "handle", "title"):
                sub_val = value.get(sub_key)
                if isinstance(sub_val, str) and sub_val.strip():
                    return sub_val.strip()
    return ""


def _extract_tags(record: dict[str, Any]) -> list[str]:
    tags: list[str] = []
    seen: set[str] = set()
    for key in _TAG_KEYS:
        value = record.get(key)
        if isinstance(value, str):
            parts = [part.strip() for part in value.split(",") if part.strip()]
            for part in parts:
                low = part.lower()
                if low not in seen:
                    seen.add(low)
                    tags.append(part)
        elif isinstance(value, list):
            for entry in value:
                tag_str = ""
                if isinstance(entry, str):
                    tag_str = entry.strip()
                elif isinstance(entry, dict):
                    tag_str = str(entry.get("name") or entry.get("slug") or entry.get("title") or "").strip()
                if tag_str and tag_str.lower() not in seen:
                    seen.add(tag_str.lower())
                    tags.append(tag_str)
    return tags


def _parse_json_payload(payload: Any, source: SourceConfig) -> list[RadarItem]:
    records = _extract_records(payload)
    items: list[RadarItem] = []
    for idx, record in enumerate(records):
        raw_title = _first_str(record, _TITLE_KEYS)
        raw_summary = _first_str(record, _SUMMARY_KEYS)
        summary = strip_html(raw_summary, max_len=400) if raw_summary else ""
        title = strip_html(raw_title, max_len=240) if raw_title else ""
        if not title and summary:
            title = summary[:80].rstrip() + ("…" if len(summary) > 80 else "")
        if not title:
            continue

        record_id = str(
            record.get("id")
            or record.get("_id")
            or record.get("slug")
            or record.get("guid")
            or record.get("uuid")
            or idx
        ).strip()

        raw_url = _first_str(record, _URL_KEYS)
        if raw_url:
            resolved_url = urljoin(source.url, raw_url)
            canonical = canonicalize_url(resolved_url)
            item_key = make_item_key(canonical, fallback_id=f"{source.id}:{record_id}")
        else:
            resolved_url = f"{source.url}#{record_id}"
            base_canonical = canonicalize_url(source.url)
            canonical = f"{base_canonical}#{record_id}"
            item_key = make_item_key(canonical, fallback_id=f"{source.id}:{record_id}")

        published_at = parse_datetime(_first_value(record, _DATE_KEYS))
        author = _extract_author(record)
        tags = _extract_tags(record)

        extra: dict[str, Any] = {}
        for extra_key in ("id", "score", "category", "source", "rank", "language"):
            if record.get(extra_key) not in (None, ""):
                extra[extra_key] = record[extra_key]

        items.append(
            RadarItem(
                item_key=item_key,
                canonical_url=canonical,
                source_id=source.id,
                source_name=source.name,
                section=source.section,
                group=source.group,
                title=title,
                url=resolved_url,
                published_at=published_at,
                summary=summary,
                author=author,
                tags=tags,
                extra=extra,
            )
        )
    return items


def _resolve_shanghai_tz() -> ZoneInfo | timezone:
    try:
        return ZoneInfo("Asia/Shanghai")
    except ZoneInfoNotFoundError:
        return timezone.utc


def _parse_shanghai_published(text: str, default_year: int) -> datetime | None:
    match = _PUBLISHED_RE.search(text)
    if not match:
        return None
    tz = _resolve_shanghai_tz()
    now_local = datetime.now(tz)
    year = int(match.group(1)) if match.group(1) else default_year
    month = int(match.group(2))
    day = int(match.group(3))
    hour = int(match.group(4))
    minute = int(match.group(5))
    try:
        dt = datetime(year, month, day, hour, minute, tzinfo=tz)
    except ValueError:
        return None
    if match.group(1) is None and (dt - now_local).days > 7:
        try:
            dt = dt.replace(year=year - 1)
        except ValueError:
            pass
    return dt.astimezone(timezone.utc)


def _strip_untrusted_markers(text: str) -> str:
    start_idx = text.find(_START_MARKER)
    if start_idx != -1:
        text = text[start_idx + len(_START_MARKER) :]
    end_idx = text.find(_END_MARKER)
    if end_idx != -1:
        text = text[:end_idx]
    return text.strip()


def _parse_markdown_payload(text: str, source: SourceConfig) -> list[RadarItem]:
    body = _strip_untrusted_markers(text)
    if not body:
        return []

    shanghai_tz = _resolve_shanghai_tz()
    default_year = datetime.now(shanghai_tz).year
    header_date: datetime | None = None

    lines = body.splitlines()
    current_category = ""
    raw_entries: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    def flush_current() -> None:
        nonlocal current
        if current is not None:
            raw_entries.append(current)
            current = None

    for raw_line in lines:
        stripped = raw_line.strip()
        if not stripped:
            continue

        if current is None and stripped.startswith("#"):
            date_match = _HEADER_DATE_RE.search(stripped)
            if date_match:
                header_date_str = date_match.group(1)
                default_year = int(header_date_str[:4])
                parsed_header = parse_datetime(header_date_str)
                if parsed_header is not None:
                    header_date = parsed_header
            continue

        cat_match = _CATEGORY_RE.match(stripped)
        if cat_match:
            flush_current()
            current_category = cat_match.group(1).strip()
            continue

        item_match = _ITEM_LINE_RE.match(raw_line)
        if item_match:
            flush_current()
            current = {
                "index": item_match.group(1),
                "title": item_match.group(2).strip(),
                "aihot_url": item_match.group(3).strip(),
                "inline_meta": (item_match.group(4) or "").strip(),
                "category": current_category,
                "body_lines": [],
            }
            continue

        if current is not None:
            if stripped.startswith("---"):
                flush_current()
                continue
            current["body_lines"].append(stripped)

    flush_current()

    items: list[RadarItem] = []
    for entry in raw_entries:
        title = strip_html(entry["title"], max_len=240)
        if not title:
            continue

        aihot_url = entry["aihot_url"]
        original_url = ""
        author = ""
        published_at: datetime | None = None
        tags: list[str] = []
        seen_tags: set[str] = set()

        def add_tag(tag_text: str) -> None:
            clean = tag_text.strip()
            if clean and clean.lower() not in seen_tags:
                seen_tags.add(clean.lower())
                tags.append(clean)

        if entry["category"]:
            add_tag(entry["category"])

        def consume_meta_segment(segment_line: str) -> None:
            nonlocal author, published_at
            for part in [p.strip() for p in re.split(r"\s*[·•]\s*", segment_line) if p.strip()]:
                if _PUBLISHED_RE.search(part):
                    if published_at is None:
                        published_at = _parse_shanghai_published(part, default_year)
                    continue
                if _OTHER_REPORTS_RE.match(part):
                    continue
                if not author:
                    author = part
                else:
                    add_tag(part)

        if entry["inline_meta"]:
            consume_meta_segment(entry["inline_meta"])

        summary_parts: list[str] = []
        reason_text = ""

        for line in entry["body_lines"]:
            src_match = _SOURCE_URL_LINE_RE.match(line)
            if src_match:
                original_url = src_match.group(1).strip()
                continue

            sum_match = _SUMMARY_PREFIX_RE.match(line)
            if sum_match:
                summary_parts.append(sum_match.group(1).strip())
                continue

            reason_match = _REASON_PREFIX_RE.match(line)
            if reason_match:
                reason_text = reason_match.group(1).strip()
                continue

            if ("·" in line or "•" in line or "发布于" in line) and not summary_parts and len(line) <= 120:
                consume_meta_segment(line)
                continue

            summary_parts.append(line)

        if reason_text:
            summary_parts.append(f"推荐理由: {reason_text}")

        if published_at is None:
            published_at = header_date

        final_url = original_url or aihot_url
        canonical = canonicalize_url(final_url)
        item_key = make_item_key(canonical, fallback_id=aihot_url or title)
        summary = strip_html(" ".join(summary_parts), max_len=400) if summary_parts else ""

        extra: dict[str, Any] = {"aihot_url": aihot_url}
        if entry["category"]:
            extra["category"] = entry["category"]
        if original_url and original_url != aihot_url:
            extra["original_url"] = original_url

        items.append(
            RadarItem(
                item_key=item_key,
                canonical_url=canonical,
                source_id=source.id,
                source_name=source.name,
                section=source.section,
                group=source.group,
                title=title,
                url=final_url,
                published_at=published_at,
                summary=summary,
                author=author,
                tags=tags,
                extra=extra,
            )
        )

    return items


def fetch(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    """Fetch AI news/tips from an aihot.news endpoint (JSON or Markdown)."""
    headers = {
        "User-Agent": AIHOT_USER_AGENT,
        "Accept-Encoding": "gzip",
        "Accept": "application/json",
    }
    if source.headers:
        headers.update(source.headers)

    if fetch_json is not _http_fetch_json:
        try:
            payload = fetch_json(source.url, headers=headers, timeout=config.http_timeout)
            if isinstance(payload, str):
                raw_text = payload
            else:
                return _parse_json_payload(payload, source)
        except json.JSONDecodeError:
            raw_text = fetch_text(source.url, headers=headers, timeout=config.http_timeout)
    else:
        raw_text = fetch_text(source.url, headers=headers, timeout=config.http_timeout)

    stripped = raw_text.lstrip("\ufeff \t\r\n")
    if not stripped:
        return []

    if stripped[0] in ("{", "["):
        try:
            payload = json.loads(stripped)
            return _parse_json_payload(payload, source)
        except json.JSONDecodeError:
            pass

    return _parse_markdown_payload(raw_text, source)

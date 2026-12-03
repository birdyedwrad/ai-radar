"""Swiss International Style HTML briefing & historical archive generator."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any
from urllib.parse import urlparse

_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U00002604"
    "\U00002607-\U000027BF"
    "\U0000FE00-\U0000FE0F"
    "\U0000200D"
    "]+",
    flags=re.UNICODE,
)
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+)\)")
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
_CODE_RE = re.compile(r"`([^`]+)`")
_DATE_PREFIX_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_SECTION_HEADING_RE = re.compile(r"^#{2,3}\s*(\d+)\.\s*(.+)$")
_ITEM_HEADING_RE = re.compile(r"^#{4,6}\s+(.+)$")
_TAG_PREFIX_RE = re.compile(r"^\[([^\]]+)\]\s*(.+)$")
_TOP_BULLET_RE = re.compile(r"^(?:[-*]|\d+\.)\s+(.+)$")
_SUB_BULLET_RE = re.compile(r"^\s{2,}[-*]\s+(.+)$")
_BOLD_FIELD_RE = re.compile(
    r"^\*\*([^*]+)\*\*\s*(?:([（(][^）)]+[）)])\s*)?[：:]\s*(.+)$"
)
_STANDALONE_BOLD_ITEM_RE = re.compile(
    r"^\*\*[^*]+\*\*(?:\s*[（(][^）)]*[）)])?(?:\s*[·•|｜]?\s*\[[^\]]+\]\(https?://[^\s)]+\))*\s*$"
)

_SECTION_META: dict[str, tuple[str, str]] = {
    "1": ("tips", "02"),
    "2": ("picks", "03"),
    "3": ("circle", "04"),
    "4": ("actions", "05"),
    "5": ("brief", "06"),
}


@dataclass(slots=True)
class BriefingLink:
    """External reference link attached to a briefing item."""

    label: str
    url: str


@dataclass(slots=True)
class RawFeedItem:
    """Single item parsed from daily raw Markdown for full-feed browsing."""

    category: str
    category_label: str
    group: str
    title: str
    url: str
    meta: str = ""
    summary: str = ""


@dataclass(slots=True)
class BriefingPoint:
    """Structured plain-language bullet inside a briefing item."""

    label: str
    text: str


@dataclass(slots=True)
class BriefingItem:
    """Single curated item in the daily briefing."""

    tag: str
    title: str
    meta: str = ""
    points: list[BriefingPoint] = field(default_factory=list)
    links: list[BriefingLink] = field(default_factory=list)


@dataclass(slots=True)
class BriefingSection:
    """One of the 4 fixed sections in a daily briefing."""

    key: str
    index_num: str
    title: str
    note: str = ""
    empty_note: str = "今日暂无高信号更新。"
    items: list[BriefingItem] = field(default_factory=list)


@dataclass(slots=True)
class BriefingDocument:
    """Canonical structured representation of one day's briefing."""

    date: str
    window_text: str
    overview: str
    sections: list[BriefingSection] = field(default_factory=list)
    source_count: int = 28
    raw_item_count: int = 0
    curated_count: int = 0
    reading_minutes: int = 10
    generated_at: str = ""
    check_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BriefingDocument:
        """Deserialize from canonical briefing JSON."""
        sections: list[BriefingSection] = []
        for sec in data.get("sections", []):
            items: list[BriefingItem] = []
            for item in sec.get("items", []):
                points = [
                    BriefingPoint(label=str(p.get("label", "")), text=str(p.get("text", "")))
                    for p in item.get("points", [])
                ]
                links = [
                    BriefingLink(label=str(lk.get("label", "")), url=str(lk.get("url", "")))
                    for lk in item.get("links", [])
                    if lk.get("url")
                ]
                items.append(
                    BriefingItem(
                        tag=str(item.get("tag", "")),
                        title=str(item.get("title", "")),
                        meta=str(item.get("meta", "")),
                        points=points,
                        links=links,
                    )
                )
            sections.append(
                BriefingSection(
                    key=str(sec.get("key", "")),
                    index_num=str(sec.get("index_num", "")),
                    title=str(sec.get("title", "")),
                    note=str(sec.get("note", "")),
                    empty_note=str(sec.get("empty_note", "今日暂无高信号更新。")),
                    items=items,
                )
            )
        return cls(
            date=str(data.get("date", "")),
            window_text=str(data.get("window_text", "最近 48 小时")),
            overview=str(data.get("overview", "")),
            sections=sections,
            source_count=int(data.get("source_count", 28) or 28),
            raw_item_count=int(data.get("raw_item_count", 0) or 0),
            curated_count=int(data.get("curated_count", sum(len(s.items) for s in sections)) or 0),
            reading_minutes=int(data.get("reading_minutes", 10) or 10),
            generated_at=str(data.get("generated_at", "")),
            check_note=str(data.get("check_note", "")),
        )


def _strip_emojis(text: str) -> str:
    return _EMOJI_RE.sub("", text or "").strip()


def _clean_md_inline(text: str) -> str:
    cleaned = _strip_emojis(text)
    cleaned = _MD_LINK_RE.sub(r"\1", cleaned)
    cleaned = _BOLD_RE.sub(r"\1", cleaned)
    cleaned = cleaned.replace("**", "")
    cleaned = _CODE_RE.sub(r"\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _extract_links_and_clean(text: str) -> tuple[str, list[BriefingLink]]:
    links: list[BriefingLink] = []
    seen_urls: set[str] = set()
    for label, url in _MD_LINK_RE.findall(text):
        clean_label = _clean_md_inline(label) or "原文"
        clean_url = url.strip()
        if clean_url and clean_url not in seen_urls:
            seen_urls.add(clean_url)
            links.append(BriefingLink(label=clean_label, url=clean_url))

    # Strip trailing link clusters like "· [原文](...) · [讨论](...)" or "（时长未知；[观看直链](...)）"
    stripped = re.sub(
        r"(?:\s*[·•|｜；;]?\s*\[[^\]]+\]\(https?://[^\s)]+\))+(?=\s*[）)。；;.]*\s*$)",
        "",
        text,
    )
    # Remove any leftover inline markdown links inside prose, keeping link label
    stripped = _MD_LINK_RE.sub(r"\1", stripped)
    stripped = _BOLD_RE.sub(r"\1", stripped)
    stripped = stripped.replace("**", "")
    stripped = _strip_emojis(stripped)
    stripped = re.sub(r"[（(]\s*[；;，,·\s]*[）)]", "", stripped)
    stripped = re.sub(r"\s*[；;，,·]+\s*([）)])", r"\1", stripped)
    stripped = re.sub(r"\s*[·｜|]\s*$", "", stripped)
    stripped = re.sub(r"\s+", " ", stripped).strip()
    return stripped, links


def _split_heading_and_links(raw_line: str) -> tuple[str, str, str, list[BriefingLink]]:
    """Parse item headline into (tag, title, meta, links)."""
    text_no_links, links = _extract_links_and_clean(raw_line)
    bold_match = _BOLD_RE.search(_strip_emojis(raw_line))
    if bold_match:
        core = _clean_md_inline(bold_match.group(1))
        after_bold = _strip_emojis(raw_line[bold_match.end() :])
        after_clean, _ = _extract_links_and_clean(after_bold)
        after_clean = after_clean.strip(" ：:—-·|｜")
    else:
        core = text_no_links
        after_clean = ""

    tag = ""
    title = core
    tag_match = _TAG_PREFIX_RE.match(core)
    if tag_match:
        tag = tag_match.group(1).strip()
        title = tag_match.group(2).strip()
    elif "：" in core:
        head, tail = core.split("：", 1)
        if len(head.strip()) <= 24:
            tag = head.strip()
            title = tail.strip() or core
    elif ":" in core:
        head, tail = core.split(":", 1)
        if len(head.strip()) <= 24:
            tag = head.strip()
            title = tail.strip() or core

    # Detect 《...》 or trailing meta inside parentheses
    meta = after_clean
    if not meta and "（" in title and title.endswith("）"):
        idx = title.rfind("（")
        candidate = title[idx + 1 : -1].strip()
        if any(k in candidate for k in ("赞", "时长", "观看", "分钟", "views")):
            meta = candidate
            title = title[:idx].strip()

    return tag, title, meta, links


def _parse_header_line(line: str, date: str, window_text: str, overview: str) -> tuple[str, str, str]:
    clean = _clean_md_inline(line)
    parts = [p.strip() for p in re.split(r"[|｜]", clean) if p.strip()]
    for part in parts:
        sep = "：" if "：" in part else ":"
        if part.startswith("早报日期"):
            m = _DATE_PREFIX_RE.search(part)
            if m:
                date = m.group(1)
        elif part.startswith("覆盖时间窗") and sep in part:
            window_text = part.split(sep, 1)[1].strip()
        elif part.startswith("今日总览") and sep in part:
            overview = part.split(sep, 1)[1].strip()
    return date, window_text, overview


def parse_briefing_markdown(
    md_text: str,
    fallback_date: str = "",
    report_meta: dict[str, Any] | None = None,
) -> BriefingDocument:
    """Parse structured Chinese daily briefing Markdown into a BriefingDocument."""
    date = fallback_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    window_text = "最近 48 小时"
    overview = ""

    sections: list[BriefingSection] = []
    current_section: BriefingSection | None = None
    current_item: BriefingItem | None = None
    in_self_check = False

    def _flush_item() -> None:
        nonlocal current_item
        if current_section is not None and current_item is not None:
            current_section.items.append(current_item)
        current_item = None

    for raw_line in md_text.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped or stripped == "---":
            continue

        if stripped.startswith("## 输出自检") or stripped.startswith("## 自检"):
            in_self_check = True
            _flush_item()
            continue
        if in_self_check:
            continue

        if "早报日期" in stripped and ("今日总览" in stripped or "覆盖时间窗" in stripped):
            date, window_text, overview = _parse_header_line(stripped, date, window_text, overview)
            continue

        sec_match = _SECTION_HEADING_RE.match(stripped)
        if sec_match:
            _flush_item()
            num_str = sec_match.group(1).strip()
            raw_title = _clean_md_inline(sec_match.group(2))
            key, index_num = _SECTION_META.get(num_str, (f"sec_{num_str}", f"{int(num_str) + 1:02d}"))
            current_section = BriefingSection(key=key, index_num=index_num, title=raw_title)
            sections.append(current_section)
            continue

        if current_section is None:
            if not overview and not stripped.startswith("#") and not stripped.startswith(">"):
                overview = _clean_md_inline(stripped)
            continue

        if stripped.startswith(">"):
            note_text = _clean_md_inline(stripped.lstrip(">").strip())
            if note_text:
                current_section.note = f"{current_section.note} {note_text}".strip()
            continue

        # Sub-bullet under an item (indented 2+ spaces, or unindented "**label**：text" field line)
        sub_match = _SUB_BULLET_RE.match(line)
        field_match = _BOLD_FIELD_RE.match(stripped) if current_item is not None else None
        if (sub_match or field_match) and current_item is not None:
            body_raw = sub_match.group(1).strip() if sub_match else stripped
            point_label = ""
            bold_label = _BOLD_FIELD_RE.match(body_raw)
            if bold_label:
                point_label = _clean_md_inline(bold_label.group(1))
                meta_suffix = (bold_label.group(2) or "").strip()
                if meta_suffix:
                    point_label = f"{point_label} {meta_suffix}"
                body_raw = bold_label.group(3).strip()
            elif not body_raw.startswith("**") and "：" in body_raw:
                maybe_lbl, rest = body_raw.split("：", 1)
                if len(_clean_md_inline(maybe_lbl)) <= 12:
                    point_label = _clean_md_inline(maybe_lbl)
                    body_raw = rest.strip()

            clean_text, sub_links = _extract_links_and_clean(body_raw)
            if clean_text:
                current_item.points.append(BriefingPoint(label=point_label, text=clean_text))
            existing_urls = {lk.url for lk in current_item.links}
            for lk in sub_links:
                if lk.url not in existing_urls:
                    current_item.links.append(lk)
                    existing_urls.add(lk.url)
            continue

        # Top-level item bullet, numbered item, #### heading, or standalone **title** line
        top_match = _TOP_BULLET_RE.match(stripped)
        item_heading_match = _ITEM_HEADING_RE.match(stripped)
        standalone_bold = bool(_STANDALONE_BOLD_ITEM_RE.match(stripped))
        if top_match or item_heading_match or standalone_bold:
            _flush_item()
            raw_heading = (
                top_match.group(1)
                if top_match
                else (item_heading_match.group(1) if item_heading_match else stripped)
            )
            tag, title, meta, links = _split_heading_and_links(raw_heading)
            if title:
                current_item = BriefingItem(tag=tag, title=title, meta=meta, links=links)
            continue

        # Continuation / standalone line inside a section (e.g., quiet day note or meta+link line)
        if current_item is None:
            clean_note = _clean_md_inline(stripped)
            if clean_note and "暂无" in clean_note:
                current_section.empty_note = clean_note
        else:
            clean_text, extra_links = _extract_links_and_clean(stripped)
            if clean_text:
                inner_meta = clean_text.strip("（）() ")
                if (
                    not current_item.meta
                    and clean_text.startswith(("（", "("))
                    and clean_text.endswith(("）", ")"))
                    and any(k in inner_meta for k in ("时长", "观看", "分钟", "views", "赞"))
                ):
                    current_item.meta = inner_meta
                else:
                    current_item.points.append(BriefingPoint(label="", text=clean_text))
            existing_urls = {lk.url for lk in current_item.links}
            for lk in extra_links:
                if lk.url not in existing_urls:
                    current_item.links.append(lk)
                    existing_urls.add(lk.url)

    _flush_item()

    curated_count = sum(len(sec.items) for sec in sections)
    total_chars = len(overview) + sum(
        len(it.title) + sum(len(p.text) for p in it.points)
        for sec in sections
        for it in sec.items
    )
    reading_minutes = max(3, min(20, round(total_chars / 280) or 3))

    source_count = 28
    raw_item_count = 0
    if report_meta and isinstance(report_meta.get("totals"), dict):
        totals = report_meta["totals"]
        source_count = int(totals.get("ok", 0) or 0) or int(totals.get("sources", 28) or 28)
        raw_item_count = int(totals.get("filtered_count", 0) or 0)

    return BriefingDocument(
        date=date,
        window_text=window_text,
        overview=overview or "今日全球 AI 核心动态、实用工程工具与精选视听汇总。",
        sections=sections,
        source_count=source_count,
        raw_item_count=raw_item_count,
        curated_count=curated_count,
        reading_minutes=reading_minutes,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    )


_RAW_ITEM_LINE_RE = re.compile(r"^- \*\*\[(.*)\]\((https?://[^\s)]+)\)\*\*\s*$")
_RAW_MEDIA_TAIL_RE = re.compile(r"\s*\|\s*媒体:\s*.*$")
_RAW_CAT_ORDER: tuple[tuple[str, str], ...] = (
    ("official", "官方点名"),
    ("showcase", "作品与应用"),
    ("x", "X 社区"),
    ("bilibili", "B 站"),
    ("github", "GitHub"),
    ("hn", "HN 讨论"),
    ("youtube", "YouTube"),
    ("tools", "工具更新"),
    ("other", "其他"),
)


def _classify_raw_category(h2_title: str, h3_title: str) -> tuple[str, str]:
    h2_low = h2_title.lower()
    h3_low = h3_title.lower()
    if "官方" in h2_title:
        return "official", "官方点名"
    if "可以直接试" in h2_title:
        return "showcase", "作品与应用"
    if "B 站" in h2_title:
        return "bilibili", "B 站"
    if "x 动态" in h2_low or h3_title.startswith("@"):
        return "x", "X 社区"
    if "核心工具" in h2_title or "五大厂" in h2_title:
        return "tools", "工具更新"
    if "youtube" in h2_low:
        return "youtube", "YouTube"
    if "github" in h3_low:
        return "github", "GitHub"
    if "hacker news" in h3_low or "show hn" in h3_low:
        return "hn", "HN 讨论"
    return "other", "其他"


def parse_raw_markdown_items(raw_md_text: str) -> list[RawFeedItem]:
    """Parse YYYY-MM-DD-raw.md into structured items for the interactive raw explorer."""
    items: list[RawFeedItem] = []
    current_h2 = ""
    current_h3 = ""
    current: RawFeedItem | None = None

    def _flush_raw() -> None:
        nonlocal current
        if current is not None:
            items.append(current)
            current = None

    for raw_line in raw_md_text.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("## 抓取状态汇总"):
            break
        if stripped.startswith("## "):
            _flush_raw()
            current_h2 = stripped[3:].strip()
            current_h3 = ""
            continue
        if stripped.startswith("### "):
            _flush_raw()
            current_h3 = stripped[4:].strip()
            continue

        item_match = _RAW_ITEM_LINE_RE.match(stripped)
        if item_match:
            _flush_raw()
            cat, cat_label = _classify_raw_category(current_h2, current_h3)
            raw_title = item_match.group(1).replace("\\[", "[").replace("\\]", "]")
            title = _strip_emojis(raw_title)
            url = item_match.group(2).strip()
            group = _strip_emojis(current_h3 or current_h2)
            current = RawFeedItem(
                category=cat,
                category_label=cat_label,
                group=group,
                title=title or url,
                url=url,
            )
            continue

        if current is not None and raw_line.startswith("  - "):
            body = raw_line[4:].strip()
            if not current.meta and (
                " · " in body or "UTC" in body or "views" in body or "pts /" in body or "★ " in body
            ):
                clean_meta = _strip_emojis(_MD_LINK_RE.sub(r"\1", body)).replace("`", "")
                current.meta = clean_meta
            else:
                clean_sum = _RAW_MEDIA_TAIL_RE.sub("", body).strip()
                clean_sum = _clean_md_inline(clean_sum)
                if len(clean_sum) > 220:
                    clean_sum = clean_sum[:219].rstrip() + "…"
                if clean_sum:
                    current.summary = f"{current.summary} {clean_sum}".strip()

    _flush_raw()
    return items


def render_briefing_html(
    doc: BriefingDocument,
    prev_date: str | None = None,
    archive_href: str = "index.html",
    show_aihot_link: bool = True,
    raw_items: list[RawFeedItem] | None = None,
    research_href: str | None = None,
    page_title_prefix: str = "AI Radar 每日情报",
    brand_label: str = "AI RADAR",
    raw_href: str | None = None,
    raw_section_title: str | None = None,
    media: dict[str, str] | None = None,
    backfill_href: str | None = None,
) -> str:
    """Fallback page for days that only have a Markdown briefing (no structured radar JSON)."""
    from ai_radar.html_minimal import render_minimal_page

    return render_minimal_page(
        doc,
        media=media,
        raw_items=raw_items,
        prev_date=prev_date,
        archive_href=archive_href,
        research_href=research_href,
        raw_href=raw_href,
        page_title_prefix=page_title_prefix,
        brand_label=brand_label,
        raw_title=raw_section_title,
        backfill_href=backfill_href,
    )


def render_archive_index_html(
    entries: list[dict[str, Any]],
    latest_href: str = "latest-briefing.html",
    show_aihot_link: bool = True,
    research_href: str | None = None,
) -> str:
    """Archive list page for the local daily folder."""
    from ai_radar.html_minimal import render_minimal_archive

    return render_minimal_archive(entries, latest_href=latest_href, research_href=research_href)


def _atomic_write_text(target_path: Path, content: str) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target_path.name}.",
        suffix=".tmp",
        dir=str(target_path.parent),
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, target_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _infer_date_from_path(path: Path) -> str:
    m = _DATE_PREFIX_RE.search(path.name)
    if m:
        return m.group(1)
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _load_report_meta(daily_dir: Path) -> dict[str, Any] | None:
    report_path = daily_dir / "latest-report.json"
    if not report_path.exists():
        return None
    try:
        data = json.loads(report_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def _discover_archive_docs(daily_dir: Path) -> list[BriefingDocument]:
    docs_by_date: dict[str, BriefingDocument] = {}
    for json_path in sorted(daily_dir.glob("????-??-??-briefing.json")):
        try:
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            doc = BriefingDocument.from_dict(payload)
            if doc.date:
                docs_by_date[doc.date] = doc
        except (OSError, ValueError, TypeError):
            continue

    for md_path in sorted(daily_dir.glob("????-??-??-briefing.md")):
        date_str = _infer_date_from_path(md_path)
        if date_str in docs_by_date:
            continue
        try:
            doc = parse_briefing_markdown(
                md_path.read_text(encoding="utf-8"),
                fallback_date=date_str,
            )
            docs_by_date[doc.date] = doc
        except OSError:
            continue

    return [docs_by_date[d] for d in sorted(docs_by_date.keys(), reverse=True)]


def _load_radar_for_date(daily_dir: Path, date_str: str):
    """Structured (use-case) briefing for a date, or None for older Markdown-only days."""
    from ai_radar.radar_schema import RadarDoc

    path = daily_dir / f"{date_str}-radar.json"
    if not path.exists():
        return None
    try:
        return RadarDoc.from_dict(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError):
        return None


def _apply_radar_stats(doc: BriefingDocument, daily_dir: Path) -> None:
    """Take item count and reading time from the structured radar JSON when the day has one.

    The Markdown briefing uses unnumbered headings (## 作品墙), which the Markdown parser
    does not split into sections, so its own counts come out as 0.
    """
    from ai_radar.radar_schema import reading_minutes

    radar = _load_radar_for_date(daily_dir, doc.date)
    if radar is None:
        return
    doc.curated_count = len(radar.entries)
    doc.reading_minutes = reading_minutes(radar)


def _latest_backfill(daily_dir: Path) -> Path | None:
    """Most recent month backfill folder next to the daily folder (state/backfill/YYYY-MM)."""
    root = daily_dir.parent / "backfill"
    months = sorted(p for p in root.glob("????-??") if (p / "index.html").exists()) if root.is_dir() else []
    return months[-1] if months else None


def _render_day(
    doc: BriefingDocument,
    daily_dir: Path,
    *,
    prev_date: str | None,
    archive_href: str = "index.html",
    research_href: str | None = None,
    backfill_href: str | None = None,
) -> str:
    """Render one day: use-case page when a structured briefing exists, else the Markdown page."""
    radar = _load_radar_for_date(daily_dir, doc.date)
    raw_items = _load_raw_items_for_date(daily_dir, doc.date)
    media = _load_media_for_date(daily_dir, doc.date)
    if radar is not None:
        from ai_radar.html_radar import render_radar_page
        from ai_radar.radar_schema import load_taxonomy

        profile = Path(__file__).resolve().parents[2] / "config" / "profile.yaml"
        return render_radar_page(
            radar,
            taxonomy=load_taxonomy(profile),
            media=media,
            raw_items=raw_items,
            prev_date=prev_date,
            archive_href=archive_href,
            research_href=research_href,
            backfill_href=backfill_href,
        )
    return render_briefing_html(
        doc,
        prev_date=prev_date,
        archive_href=archive_href,
        raw_items=raw_items,
        research_href=research_href,
        media=media,
        backfill_href=backfill_href,
    )


def _archive_entry(doc: BriefingDocument, daily_dir: Path) -> dict[str, Any]:
    radar = _load_radar_for_date(daily_dir, doc.date)
    return {
        "date": doc.date,
        "curated_count": len(radar.entries) if radar else doc.curated_count,
        "overview": (radar.overview if radar else doc.overview),
        "has_raw": (daily_dir / f"{doc.date}-raw.md").exists(),
    }


def _load_media_for_date(daily_dir: Path, date_str: str) -> dict[str, str]:
    path = daily_dir / f"{date_str}-media.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}


def _load_raw_items_for_date(daily_dir: Path, date_str: str) -> list[RawFeedItem]:
    raw_path = daily_dir / f"{date_str}-raw.md"
    if not raw_path.is_file():
        return []
    try:
        return parse_raw_markdown_items(raw_path.read_text(encoding="utf-8"))
    except OSError:
        return []


def build_daily_html(
    input_path: Path,
    daily_dir: Path | None = None,
    rebuild_all: bool = False,
) -> tuple[Path, Path, Path, Path]:
    """Build dated JSON, dated HTML, latest-briefing.html, and archive index.html."""
    resolved_input = input_path.resolve()
    target_dir = (daily_dir or resolved_input.parent).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    report_meta = _load_report_meta(target_dir)

    raw_text = resolved_input.read_text(encoding="utf-8")
    if resolved_input.suffix.lower() == ".json":
        doc = BriefingDocument.from_dict(json.loads(raw_text))
    else:
        doc = parse_briefing_markdown(
            raw_text,
            fallback_date=_infer_date_from_path(resolved_input),
            report_meta=report_meta,
        )

    check_path = target_dir / f"{doc.date}-briefing-check.json"
    if check_path.exists():
        try:
            check_data = json.loads(check_path.read_text(encoding="utf-8"))
            doc.check_note = str(check_data.get("summary") or "出处与数字均能在原始素材中找到")
        except (json.JSONDecodeError, OSError):
            pass

    _apply_radar_stats(doc, target_dir)
    json_path = target_dir / f"{doc.date}-briefing.json"
    _atomic_write_text(json_path, json.dumps(doc.to_dict(), ensure_ascii=False, indent=2) + "\n")

    archive_docs = _discover_archive_docs(target_dir)
    all_dates = [d.date for d in archive_docs]

    def _prev_date_for(cur_date: str) -> str | None:
        try:
            idx = all_dates.index(cur_date)
        except ValueError:
            return None
        return all_dates[idx + 1] if idx + 1 < len(all_dates) else None

    dated_html_path = target_dir / f"{doc.date}-briefing.html"
    latest_html_path = target_dir / "latest-briefing.html"
    bf = _latest_backfill(target_dir)
    bf_href = f"../backfill/{bf.name}/index.html" if bf else None
    rendered_html = _render_day(doc, target_dir, prev_date=_prev_date_for(doc.date), backfill_href=bf_href)
    _atomic_write_text(dated_html_path, rendered_html)
    _atomic_write_text(latest_html_path, rendered_html)

    if rebuild_all:
        for arch_doc in archive_docs:
            if arch_doc.date == doc.date:
                continue
            arch_json = target_dir / f"{arch_doc.date}-briefing.json"
            if not arch_json.exists():
                _atomic_write_text(
                    arch_json,
                    json.dumps(arch_doc.to_dict(), ensure_ascii=False, indent=2) + "\n",
                )
            arch_html = _render_day(arch_doc, target_dir, prev_date=_prev_date_for(arch_doc.date), backfill_href=bf_href)
            _atomic_write_text(target_dir / f"{arch_doc.date}-briefing.html", arch_html)

    archive_entries = [_archive_entry(d, target_dir) for d in archive_docs]
    index_html_path = target_dir / "index.html"
    _atomic_write_text(index_html_path, render_archive_index_html(archive_entries))

    return json_path, dated_html_path, latest_html_path, index_html_path


def publish_pages_site(
    daily_dir: Path,
    publish_dir: Path,
    monthly_dir: Path | None = None,
) -> tuple[Path, Path]:
    """Assemble the GitHub Pages site (see site_builder)."""
    from ai_radar.site_builder import publish_site

    return publish_site(daily_dir, publish_dir)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-radar-html",
        description="Render AI Radar daily pages and the GitHub Pages site.",
    )
    parser.add_argument(
        "input_path",
        nargs="?",
        type=Path,
        default=None,
        help="Path to briefing .md or .json (defaults to data/daily/latest-briefing.md).",
    )
    parser.add_argument(
        "--daily-dir",
        type=Path,
        default=None,
        help="Output directory for HTML & archive index (defaults to input file's parent).",
    )
    parser.add_argument(
        "--rebuild-all",
        action="store_true",
        help="Re-render all historical YYYY-MM-DD-briefing.html pages in daily-dir.",
    )
    parser.add_argument(
        "--publish-dir",
        type=Path,
        default=None,
        help="Optional GitHub Pages output directory (places latest briefing at index.html and archive at archive.html).",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="Open generated latest-briefing.html in the default macOS browser.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    project_root = Path(__file__).resolve().parents[2]
    daily_dir = args.daily_dir or (project_root / "data" / "daily")
    input_path = args.input_path or (daily_dir / "latest-briefing.md")

    if not input_path.exists():
        if args.publish_dir is not None:
            index_html, archive_html = publish_pages_site(daily_dir, args.publish_dir)
            print(f"Pages Index:   {index_html}")
            print(f"Pages Archive: {archive_html}")
            return 0
        print(f"Error: briefing file not found: {input_path}", file=sys.stderr)
        return 1

    json_path, dated_html, latest_html, index_html = build_daily_html(
        input_path=input_path,
        daily_dir=args.daily_dir,
        rebuild_all=args.rebuild_all,
    )
    print(f"JSON:   {json_path}")
    print(f"HTML:   {dated_html}")
    print(f"Latest: {latest_html}")
    print(f"Index:  {index_html}")

    if args.publish_dir is not None:
        pages_index, pages_archive = publish_pages_site(
            args.daily_dir or input_path.resolve().parent,
            args.publish_dir,
        )
        print(f"Pages Index:   {pages_index}")
        print(f"Pages Archive: {pages_archive}")

    if args.open and sys.platform == "darwin":
        subprocess.run(["open", str(latest_html)], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

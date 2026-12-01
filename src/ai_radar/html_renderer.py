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
import shutil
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
_RAW_INDEX = "07"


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


def _domain_label(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host.removeprefix("www.") or "外链"


def _render_inline_code_html(text: str) -> str:
    parts = re.split(r"(`[^`]+`)", text)
    rendered: list[str] = []
    for part in parts:
        if len(part) >= 2 and part.startswith("`") and part.endswith("`"):
            rendered.append(f"<code>{html.escape(part[1:-1])}</code>")
        else:
            rendered.append(html.escape(part))
    return "".join(rendered)


_SWISS_CSS = """
  /* 风格：瑞士国际主义（Swiss International Typographic Style）
     色板：米白纸 #F4F1EA · 墨黑 #111111 · 瑞士红 #DA291C · 辅助三级灰
     约束：12 栏网格 · 左对齐右不齐 · 仅 Regular(400)/Bold(700) · 无圆角无阴影无渐变 */
  :root {
    --c-bg: #F4F1EA;
    --c-surface: #FFFFFF;
    --c-text: #111111;
    --c-text-2: #57534E;
    --c-line: #111111;
    --c-line-soft: #D8D4CC;
    --c-accent: #DA291C;
    --c-accent-hover: #BC251A;
    --c-on-accent: #FFFFFF;
    --c-focus: #DA291C;
    --c-disabled-bg: #D8D4CC;
    --c-disabled-text: #57534E;
    --font: "Helvetica Neue", Helvetica, Inter, Arial, "PingFang SC", "Noto Sans SC", sans-serif;
    --cols: 12;
    --gutter: 24px;
    --margin: 48px;
    --fs-display: clamp(56px, 9vw, 128px);
    --fs-number: clamp(38px, 5vw, 72px);
    --fs-head: clamp(22px, 2.1vw, 30px);
    --fs-body: 17px;
    --fs-note: 13px;
  }
  *, *::before, *::after { box-sizing: border-box; }
  html { -webkit-text-size-adjust: 100%; }
  body {
    margin: 0;
    background: var(--c-bg);
    color: var(--c-text);
    font-family: var(--font);
    font-size: var(--fs-body);
    font-weight: 400;
    line-height: 1.55;
    text-align: left;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(var(--cols), minmax(0, 1fr));
    column-gap: var(--gutter);
    padding: 0 var(--margin);
  }
  .num { font-variant-numeric: tabular-nums; }
  .note { font-size: var(--fs-note); line-height: 1.45; }
  .muted { color: var(--c-text-2); }
  .red { color: var(--c-accent); }
  code {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.88em;
    background: var(--c-surface);
    padding: 0 3px;
    overflow-wrap: anywhere;
  }

  /* 顶栏 */
  .top {
    padding-top: 20px;
    padding-bottom: 20px;
    align-items: baseline;
    border-bottom: 1px solid var(--c-line);
    row-gap: 8px;
  }
  .top .brand { grid-column: 1 / span 3; font-weight: 700; font-size: var(--fs-note); letter-spacing: 0.04em; }
  .top .meta { grid-column: 4 / span 5; font-size: var(--fs-note); }
  .top nav {
    grid-column: 9 / span 4;
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    font-size: var(--fs-note);
  }
  .top nav a { color: var(--c-text); text-decoration: none; font-weight: 700; }
  .top nav a:hover { text-decoration: underline; text-underline-offset: 3px; }
  .top nav a:focus-visible { outline: 2px solid var(--c-focus); outline-offset: 3px; }

  /* 首屏 */
  .hero { padding-top: 44px; padding-bottom: 52px; row-gap: 24px; position: relative; }
  .hero .index { grid-column: 1 / span 1; font-weight: 700; font-size: var(--fs-note); padding-top: 0.4em; }
  .hero h1 {
    grid-column: 2 / span 8;
    margin: 0;
    font-weight: 700;
    font-size: var(--fs-display);
    line-height: 1.05;
    letter-spacing: -0.04em;
  }
  .hero h1 .en {
    display: block;
    font-size: var(--fs-head);
    letter-spacing: -0.01em;
    line-height: 1.25;
    margin-top: 18px;
    font-weight: 400;
  }
  .hero .disc {
    grid-column: 10 / span 3;
    align-self: start;
    aspect-ratio: 1;
    background: var(--c-text);
    border-radius: 50%;
    margin-top: 0.15em;
    position: relative;
  }
  .hero .disc::after {
    content: "";
    position: absolute;
    left: 50%;
    top: -44px;
    height: 44px;
    border-left: 1px solid var(--c-line);
  }
  .hero .sub {
    grid-column: 2 / span 5;
    font-size: var(--fs-head);
    font-weight: 700;
    line-height: 1.3;
    margin: 0;
  }
  .hero .when { grid-column: 7 / span 3; margin: 0; }
  .hero .when b { display: block; font-size: var(--fs-head); line-height: 1.2; font-weight: 700; }
  .hero .cta {
    grid-column: 10 / span 3;
    display: flex;
    flex-direction: column;
    gap: 10px;
    align-items: flex-start;
  }

  /* 按钮五态（严格无圆角） */
  .btn {
    font: 700 15px/1 var(--font);
    padding: 14px 22px;
    border: 1px solid var(--c-accent);
    background: var(--c-accent);
    color: var(--c-on-accent);
    cursor: pointer;
    border-radius: 0;
    text-decoration: none;
    display: inline-block;
    text-align: left;
  }
  .btn:hover { background: var(--c-accent-hover); border-color: var(--c-accent-hover); }
  .btn:focus-visible { outline: 2px solid var(--c-focus); outline-offset: 4px; }
  .btn:active { background: var(--c-text); border-color: var(--c-text); }
  .btn:disabled, .btn[aria-disabled="true"] {
    background: var(--c-disabled-bg);
    border-color: var(--c-disabled-bg);
    color: var(--c-disabled-text);
    cursor: not-allowed;
  }
  .btn-line { background: transparent; color: var(--c-text); border-color: var(--c-line); }
  .btn-line:hover { background: var(--c-text); color: var(--c-bg); border-color: var(--c-text); }
  .btn-line:focus-visible { outline: 2px solid var(--c-focus); outline-offset: 4px; }
  .btn-line:active { background: var(--c-accent); border-color: var(--c-accent); color: var(--c-on-accent); }
  .btn-line.is-active { background: var(--c-text); color: var(--c-bg); border-color: var(--c-text); }
  .btn-sm { font-size: var(--fs-note); padding: 10px 14px; }

  /* 关键数字 */
  .figures { border-top: 1px solid var(--c-line); padding-top: 20px; padding-bottom: 48px; }
  .figures .index { grid-column: 1 / span 1; font-weight: 700; font-size: var(--fs-note); }
  .fig { grid-column: span 3; margin: 0; }
  .fig:nth-of-type(1) { grid-column: 2 / span 3; }
  .fig dt { font-size: var(--fs-note); color: var(--c-text-2); margin-bottom: 8px; }
  .fig dd { margin: 0; font-weight: 700; font-size: var(--fs-number); line-height: 1; letter-spacing: -0.03em; }
  .fig dd small { font-size: var(--fs-body); letter-spacing: 0; margin-left: 6px; font-weight: 400; }

  /* 筛选条 */
  .filterbar {
    border-top: 1px solid var(--c-line);
    padding-top: 16px;
    padding-bottom: 16px;
    align-items: center;
    row-gap: 12px;
  }
  .filterbar .label { grid-column: 2 / span 2; font-size: var(--fs-note); font-weight: 700; }
  .filterbar .controls { grid-column: 4 / span 9; display: flex; flex-wrap: wrap; gap: 8px; }

  /* 正文板块 */
  .band { border-top: 1px solid var(--c-line); padding-top: 28px; padding-bottom: 56px; row-gap: 20px; }
  .band.is-hidden { display: none; }
  .band .index { grid-column: 1 / span 1; font-weight: 700; font-size: var(--fs-note); padding-top: 4px; }
  .band .rail { grid-column: 2 / span 3; align-self: start; }
  .band .rail h2 { margin: 0; font-size: var(--fs-head); font-weight: 700; line-height: 1.2; }
  .band .rail p { margin: 12px 0 0; }
  .band .entries { grid-column: 5 / span 8; list-style: none; margin: 0; padding: 0; }

  .entry {
    padding: 20px 0;
    border-bottom: 1px solid var(--c-line-soft);
    overflow-wrap: anywhere;
  }
  .entry:first-child { padding-top: 0; }
  .entry:last-child { border-bottom: none; padding-bottom: 0; }
  .entry-top {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 14px;
    align-items: baseline;
    margin-bottom: 6px;
  }
  .entry-tag {
    font-size: var(--fs-note);
    font-weight: 700;
    padding: 2px 8px;
    border: 1px solid var(--c-line);
    background: var(--c-surface);
  }
  .entry-meta { font-size: var(--fs-note); color: var(--c-text-2); }
  .entry-title {
    margin: 0 0 10px;
    font-size: 20px;
    font-weight: 700;
    line-height: 1.35;
  }
  .entry-points { margin: 0; padding-left: 18px; }
  .entry-points li { margin: 6px 0; line-height: 1.75; }
  .entry-points li b { font-weight: 700; }
  .entry-links {
    margin-top: 12px;
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
  }
  .quiet-box {
    grid-column: 5 / span 8;
    padding: 20px;
    background: var(--c-surface);
    border-left: 2px solid var(--c-line);
    margin: 0;
  }

  /* 全量速览区 */
  .raw-controls {
    grid-column: 5 / span 8;
    display: flex;
    flex-direction: column;
    gap: 12px;
    margin-bottom: 18px;
  }
  .raw-pills { display: flex; flex-wrap: wrap; gap: 8px; }
  .raw-list { grid-column: 5 / span 8; list-style: none; margin: 0; padding: 0; }
  .raw-row { padding: 12px 0; border-bottom: 1px solid var(--c-line-soft); overflow-wrap: anywhere; }
  .raw-row.is-hidden, .raw-row.is-collapsed { display: none; }
  .raw-head { display: flex; flex-wrap: wrap; gap: 6px 10px; align-items: baseline; margin-bottom: 4px; }
  .raw-title { font-weight: 700; font-size: 16px; color: var(--c-text); text-decoration: none; line-height: 1.4; }
  .raw-title:hover { color: var(--c-accent); text-decoration: underline; }
  .raw-sum { margin: 4px 0 0; font-size: 14px; color: var(--c-text-2); line-height: 1.55; }
  .raw-more { grid-column: 5 / span 8; margin-top: 16px; display: flex; align-items: center; gap: 12px; }

  /* 归档搜索与表格 */
  .archive-search {
    grid-column: 2 / span 11;
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    align-items: center;
    margin-bottom: 24px;
  }
  .input-box {
    font: 400 16px/1.2 var(--font);
    padding: 12px 14px;
    border: 1px solid var(--c-line);
    background: var(--c-surface);
    color: var(--c-text);
    border-radius: 0;
    min-width: 260px;
    flex: 1 1 280px;
  }
  .input-box:focus-visible { outline: 2px solid var(--c-focus); outline-offset: 2px; }
  .archive-list { grid-column: 2 / span 11; list-style: none; margin: 0; padding: 0; }
  .archive-row {
    display: grid;
    grid-template-columns: 140px 100px 1fr auto;
    column-gap: var(--gutter);
    align-items: baseline;
    padding: 18px 0;
    border-bottom: 1px solid var(--c-line-soft);
  }
  .archive-row.is-hidden { display: none; }
  .archive-row .date { font-weight: 700; font-size: 20px; }
  .archive-row .count { font-size: var(--fs-note); color: var(--c-text-2); }
  .archive-row .sum { font-size: var(--fs-body); }
  .archive-row .acts { display: flex; flex-wrap: wrap; gap: 8px; }

  /* 页脚 */
  .foot { border-top: 1px solid var(--c-line); padding-top: 20px; padding-bottom: 36px; row-gap: 12px; }
  .foot p { grid-column: 2 / span 6; margin: 0; line-height: 1.75; }
  .foot p + p { grid-column: 8 / span 5; }
  .foot a { color: var(--c-text); }

  /* 12 栏网格线开关（按 G 键） */
  .overlay { position: fixed; inset: 0; pointer-events: none; display: none; z-index: 9; }
  .overlay.on { display: grid; }
  .overlay span {
    background: rgba(218, 41, 28, 0.08);
    border-left: 1px solid rgba(218, 41, 28, 0.35);
    border-right: 1px solid rgba(218, 41, 28, 0.35);
  }

  /* 入场动效：只做位移，不动透明度，确保首帧可见 */
  @media (prefers-reduced-motion: no-preference) {
    .reveal { animation: rise 500ms cubic-bezier(0.2, 0, 0, 1); animation-delay: calc(var(--i, 0) * 60ms); }
    @keyframes rise { from { transform: translateY(12px); } to { transform: none; } }
  }
  @media print {
    .reveal { animation: none !important; }
    .overlay, .filterbar, .archive-search { display: none !important; }
  }

  @media (max-width: 1024px) {
    .top .brand { grid-column: 1 / span 4; }
    .top .meta { grid-column: 5 / span 8; }
    .top nav { grid-column: 1 / -1; }
    .hero h1 { grid-column: 2 / span 11; }
    .hero .disc { display: none; }
    .hero .sub { grid-column: 2 / span 11; }
    .hero .when { grid-column: 2 / span 6; }
    .hero .cta { grid-column: 8 / span 5; }
    .fig { grid-column: span 4 !important; }
    .fig:nth-of-type(1) { grid-column: 2 / span 3 !important; }
    .filterbar .label { grid-column: 2 / span 11; }
    .filterbar .controls { grid-column: 2 / span 11; }
    .band .rail { grid-column: 2 / span 11; }
    .band .entries, .quiet-box, .raw-controls, .raw-list, .raw-more { grid-column: 2 / span 11; }
    .archive-row { grid-template-columns: 120px 1fr; row-gap: 8px; }
    .archive-row .acts { grid-column: 1 / -1; }
  }

  @media (max-width: 640px) {
    :root { --cols: 4; --gutter: 16px; --margin: 16px; --fs-body: 16px; }
    .top .brand, .top .meta, .top nav { grid-column: 1 / -1; }
    .hero { padding-top: 28px; padding-bottom: 36px; row-gap: 18px; }
    .hero .index, .figures .index, .band .index { grid-column: 1 / -1; padding-top: 0; }
    .hero h1, .hero .sub, .hero .when, .hero .cta { grid-column: 1 / -1; }
    .hero h1 { font-size: 48px; line-height: 1.1; }
    .hero h1 .en { font-size: 18px; margin-top: 10px; }
    .hero .sub { font-size: 20px; }
    .hero .cta { flex-direction: row; flex-wrap: wrap; }
    .figures { row-gap: 18px; padding-bottom: 32px; }
    .fig, .fig:nth-of-type(1) { grid-column: 1 / -1 !important; }
    .fig {
      display: grid;
      grid-template-columns: 1fr 2fr;
      align-items: baseline;
      border-bottom: 1px solid var(--c-line-soft);
      padding-bottom: 12px;
    }
    .filterbar .label, .filterbar .controls { grid-column: 1 / -1; }
    .band { padding-top: 22px; padding-bottom: 36px; }
    .band .rail, .band .entries, .quiet-box, .raw-controls, .raw-list, .raw-more { grid-column: 1 / -1; }
    .archive-search, .archive-list { grid-column: 1 / -1; }
    .input-box { min-width: 0; width: 100%; }
    .archive-row { grid-template-columns: 1fr; row-gap: 6px; }
    .foot p, .foot p + p { grid-column: 1 / -1; }
  }
"""

_GRID_SCRIPT = """
  (function () {
    var ov = document.querySelector('.overlay');
    function build() {
      var n = parseInt(getComputedStyle(document.documentElement).getPropertyValue('--cols'), 10) || 12;
      ov.innerHTML = '';
      for (var i = 0; i < n; i++) ov.appendChild(document.createElement('span'));
    }
    build();
    addEventListener('resize', build);
    addEventListener('keydown', function (e) {
      if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
      if (e.key === 'g' || e.key === 'G') ov.classList.toggle('on');
    });
  })();
"""


_SHORT_NAV_LABELS: dict[str, str] = {
    "tips": "工具技巧",
    "picks": "官方点名",
    "circle": "我的圈子",
    "actions": "我能怎么用",
    "brief": "速览",
}


def _short_nav_label(sec: BriefingSection) -> str:
    # Older archived briefings used different section titles; label them by title.
    if "核心工具" in sec.title:
        return "工具 & X"
    if "GitHub" in sec.title:
        return "GitHub & HN"
    if "YouTube" in sec.title:
        return "YouTube"
    if "灵感" in sec.title:
        return "灵感火花"
    return _SHORT_NAV_LABELS.get(sec.key, sec.title[:6])


def _render_raw_explorer_section(
    raw_items: list[RawFeedItem],
    section_title: str = "全量原始情报速览",
    max_rows: int = 250,
) -> str:
    if not raw_items:
        return ""

    display_items = raw_items[:max_rows] if max_rows > 0 else raw_items
    counts: dict[str, int] = {}
    for it in display_items:
        counts[it.category] = counts.get(it.category, 0) + 1

    pill_btns: list[str] = [
        f'<button class="btn btn-line btn-sm is-active" type="button" data-raw-cat="all">全部 (<span class="num">{len(display_items)}</span>)</button>'
    ]
    for cat_key, cat_label in _RAW_CAT_ORDER:
        cnt = counts.get(cat_key, 0)
        if cnt:
            pill_btns.append(
                f'<button class="btn btn-line btn-sm" type="button" data-raw-cat="{html.escape(cat_key)}">'
                f'{html.escape(cat_label)} (<span class="num">{cnt}</span>)</button>'
            )

    rows_html: list[str] = []
    initial_limit = 24
    for idx, it in enumerate(display_items):
        collapsed_cls = " is-collapsed" if idx >= initial_limit else ""
        search_blob = f"{it.category_label} {it.group} {it.title} {it.meta} {it.summary}".lower()
        group_badge = (
            f'<span class="entry-meta">{html.escape(it.group)}</span>'
            if it.group and it.group != it.category_label
            else ""
        )
        meta_span = (
            f'<span class="entry-meta num">{html.escape(it.meta)}</span>'
            if it.meta
            else ""
        )
        sum_p = f'<p class="raw-sum">{html.escape(it.summary)}</p>' if it.summary else ""
        rows_html.append(
            f'<li class="raw-row{collapsed_cls}" data-raw-cat="{html.escape(it.category)}" '
            f'data-raw-search="{html.escape(search_blob)}">'
            f'<div class="raw-head"><span class="entry-tag">{html.escape(it.category_label)}</span>'
            f"{group_badge}{meta_span}</div>"
            f'<a class="raw-title" href="{html.escape(it.url)}" target="_blank" rel="noopener noreferrer">'
            f"{html.escape(it.title)}</a>"
            f"{sum_p}</li>"
        )

    toggle_html = ""
    if len(display_items) > initial_limit:
        toggle_html = (
            f'<div class="raw-more">'
            f'<button id="raw-toggle" class="btn btn-line btn-sm" type="button" data-limit="{initial_limit}">'
            f'展开全部 <span class="num">{len(display_items)}</span> 条</button>'
            f'<span id="raw-status" class="note muted num">当前显示前 {initial_limit} / {len(display_items)} 条</span>'
            f"</div>"
        )

    cap_note = (
        f"完整收录今日抓回的 {len(display_items)} 条高信号原始条目，支持按渠道筛选或关键词实时检索。"
        if len(raw_items) <= len(display_items)
        else f"已截取热度最高的 {len(display_items)} / {len(raw_items)} 条原始条目，支持按渠道筛选或关键词实时检索。"
    )

    return f"""
  <section id="sec-raw" class="band grid" data-section="raw" aria-labelledby="h-raw">
    <div class="index red num">{_RAW_INDEX}</div>
    <div class="rail">
      <h2 id="h-raw">{html.escape(section_title)}</h2>
      <p class="note muted">{cap_note}</p>
    </div>
    <div class="raw-controls">
      <div class="raw-pills">{"".join(pill_btns)}</div>
      <input id="raw-q" class="input-box" type="search" placeholder="筛选全量 {len(display_items)} 条：输入 @博主、仓库名、工具或关键词…">
    </div>
    <ol id="raw-list" class="raw-list">{"".join(rows_html)}</ol>
    {toggle_html}
  </section>"""


def render_briefing_html(
    doc: BriefingDocument,
    prev_date: str | None = None,
    archive_href: str = "index.html",
    show_aihot_link: bool = True,
    raw_items: list[RawFeedItem] | None = None,
    research_href: str | None = None,
    page_title_prefix: str = "AI Radar 每日情报",
    brand_label: str = "AI RADAR · 每日情报",
    hero_title_html: str = 'AI 每日<br>情报<span class="en">Daily Intelligence Briefing</span>',
    raw_href: str | None = None,
    raw_section_title: str = "全量原始情报速览",
    media: dict[str, str] | None = None,
    theme: str = "minimal",
    backfill_href: str | None = None,
) -> str:
    """Render a BriefingDocument to a single-file HTML page (default: Minimalism theme)."""
    if theme == "minimal":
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
            brand_label=brand_label.split("·")[0].strip() or "AI RADAR",
            raw_title=None if raw_section_title == "全量原始情报速览" else raw_section_title,
            backfill_href=backfill_href,
        )
    raw_list = raw_items or []
    nav_links = [
        f'<a href="#sec-{html.escape(sec.key)}">{html.escape(sec.index_num)} {html.escape(_short_nav_label(sec))}</a>'
        for sec in doc.sections
    ]
    if raw_list:
        nav_links.append(f'<a href="#sec-raw">{_RAW_INDEX} 全量速览</a>')
    nav_links.append(f'<a href="{html.escape(archive_href)}">往期归档</a>')
    if research_href:
        nav_links.append(f'<a href="{html.escape(research_href)}">30天调研</a>')
    if show_aihot_link:
        nav_links.append('<a href="https://aihot.news/" target="_blank" rel="noopener noreferrer">aihot.news ↗</a>')

    first_sec_anchor = f"#sec-{doc.sections[0].key}" if doc.sections else "#figures"
    prev_action_html = (
        f'<a class="btn btn-line btn-sm" href="{html.escape(prev_date)}-briefing.html">上一期 ({html.escape(prev_date)})</a>'
        if prev_date
        else '<button class="btn btn-line btn-sm" type="button" disabled>暂无更早一期</button>'
    )

    filter_buttons: list[str] = [
        '<button class="btn btn-line btn-sm is-active" type="button" data-filter="all">全部板块</button>'
    ]
    for sec in doc.sections:
        disabled_attr = " disabled" if not sec.items else ""
        filter_buttons.append(
            f'<button class="btn btn-line btn-sm" type="button" data-filter="{html.escape(sec.key)}"{disabled_attr}>'
            f'{html.escape(sec.index_num)} {html.escape(sec.title)}'
            f' (<span class="num">{len(sec.items)}</span>)</button>'
        )
    if raw_list:
        filter_buttons.append(
            f'<button class="btn btn-line btn-sm" type="button" data-filter="raw">'
            f'{_RAW_INDEX} 全量速览 (<span class="num">{len(raw_list)}</span>)</button>'
        )

    sections_html: list[str] = []
    for sec in doc.sections:
        if sec.items:
            entries_html: list[str] = []
            for item in sec.items:
                tag_html = (
                    f'<span class="entry-tag">{html.escape(item.tag)}</span>'
                    if item.tag
                    else ""
                )
                meta_html = (
                    f'<span class="entry-meta num">{html.escape(item.meta)}</span>'
                    if item.meta
                    else ""
                )
                top_row = f'<div class="entry-top">{tag_html}{meta_html}</div>' if (tag_html or meta_html) else ""

                points_html = ""
                if item.points:
                    li_rows: list[str] = []
                    for pt in item.points:
                        body_html = _render_inline_code_html(pt.text)
                        if pt.label:
                            li_rows.append(f"<li><b>{html.escape(pt.label)}：</b>{body_html}</li>")
                        else:
                            li_rows.append(f"<li>{body_html}</li>")
                    points_html = f'<ul class="entry-points">{"".join(li_rows)}</ul>'

                links_html = ""
                if item.links:
                    lk_btns = [
                        f'<a class="btn btn-line btn-sm" href="{html.escape(lk.url)}" target="_blank" rel="noopener noreferrer">'
                        f'{html.escape(lk.label)} ({html.escape(_domain_label(lk.url))})</a>'
                        for lk in item.links
                    ]
                    links_html = f'<div class="entry-links">{"".join(lk_btns)}</div>'

                entries_html.append(
                    f'<li class="entry">{top_row}<h3 class="entry-title">{_render_inline_code_html(item.title)}</h3>'
                    f"{points_html}{links_html}</li>"
                )
            body_block = f'<ol class="entries">{"".join(entries_html)}</ol>'
        else:
            body_block = f'<p class="quiet-box muted">{html.escape(sec.empty_note)}</p>'

        note_html = f'<p class="note muted">{html.escape(sec.note)}</p>' if sec.note else ""
        sections_html.append(
            f"""
  <section id="sec-{html.escape(sec.key)}" class="band grid" data-section="{html.escape(sec.key)}" aria-labelledby="h-{html.escape(sec.key)}">
    <div class="index red num">{html.escape(sec.index_num)}</div>
    <div class="rail">
      <h2 id="h-{html.escape(sec.key)}">{html.escape(sec.title)}</h2>
      {note_html}
    </div>
    {body_block}
  </section>"""
        )

    mid_kpi_html = (
        f'<dl class="fig"><dt>全量捕获</dt><dd class="num">{len(raw_list)}<small>条</small></dd></dl>'
        if raw_list
        else f'<dl class="fig"><dt>监测信源</dt><dd class="num">{doc.source_count}<small>个</small></dd></dl>'
    )
    raw_explorer_html = _render_raw_explorer_section(raw_list, section_title=raw_section_title)
    check_html = (
        f" ｜ 自动核验：{html.escape(doc.check_note)}" if doc.check_note else ""
    )
    resolved_raw_href = raw_href or f"{doc.date}-raw.md"
    research_cta_html = (
        f'<a class="btn btn-line btn-sm" href="{html.escape(research_href)}">查看 30 天调研</a>'
        if research_href
        else ""
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page_title_prefix)} · {html.escape(doc.date)}</title>
<style>{_SWISS_CSS}</style>
</head>
<body>
<div class="overlay grid" aria-hidden="true"></div>

<header class="top grid">
  <div class="brand">{html.escape(brand_label)}</div>
  <div class="meta muted num">{html.escape(doc.date)} ｜ {html.escape(doc.window_text)}</div>
  <nav aria-label="板块导航">{"".join(nav_links)}</nav>
</header>

<main>
  <section class="hero grid" aria-labelledby="title">
    <div class="index red num">00</div>
    <h1 id="title" class="reveal" style="--i:0">{hero_title_html}</h1>
    <div class="disc" aria-hidden="true"></div>
    <p class="sub reveal" style="--i:1">{html.escape(doc.overview)}</p>
    <p class="when reveal" style="--i:2"><b class="num">{html.escape(doc.date)}</b><span class="muted">预计阅读 <span class="num">{doc.reading_minutes}</span> 分钟 · 简明中文版</span></p>
    <div class="cta reveal" style="--i:3">
      <a class="btn" href="{html.escape(first_sec_anchor)}">开始阅读今日简报</a>
      <a class="btn btn-line btn-sm" href="{html.escape(archive_href)}">查看往期归档</a>
      {research_cta_html}
      {prev_action_html}
    </div>
  </section>

  <section id="figures" class="figures grid" aria-label="本期数据">
    <div class="index red num">01</div>
    <dl class="fig"><dt>本期精选</dt><dd class="num">{doc.curated_count}<small>条</small></dd></dl>
    {mid_kpi_html}
    <dl class="fig"><dt>预计阅读</dt><dd class="num">{doc.reading_minutes}<small>分钟</small></dd></dl>
  </section>

  <section class="filterbar grid" aria-label="板块筛选">
    <div class="label">快速筛选</div>
    <div class="controls">{"".join(filter_buttons)}</div>
  </section>
  {"".join(sections_html)}
  {raw_explorer_html}
</main>

<footer class="foot grid">
  <p class="note">AI Radar 个人轻量级每日情报雷达 · 风格：瑞士国际主义 ｜ <a href="{html.escape(resolved_raw_href)}">查看本期原始素材</a>{check_html}</p>
  <p class="note muted">按 <b>G</b> 显示 / 隐藏 12 栏网格 ｜ 生成于 <span class="num">{html.escape(doc.generated_at or doc.date)}</span></p>
</footer>

<script>
{_GRID_SCRIPT}
  (function () {{
    var btns = document.querySelectorAll('.filterbar [data-filter]');
    var bands = document.querySelectorAll('.band[data-section]');
    btns.forEach(function (btn) {{
      btn.addEventListener('click', function () {{
        if (btn.disabled) return;
        var target = btn.getAttribute('data-filter');
        btns.forEach(function (b) {{ b.classList.remove('is-active'); }});
        btn.classList.add('is-active');
        bands.forEach(function (sec) {{
          var show = target === 'all' || sec.getAttribute('data-section') === target;
          sec.classList.toggle('is-hidden', !show);
        }});
      }});
    }});

    var rawPills = document.querySelectorAll('.raw-pills [data-raw-cat]');
    var rawInput = document.getElementById('raw-q');
    var rawRows = document.querySelectorAll('#raw-list .raw-row');
    var rawToggle = document.getElementById('raw-toggle');
    var rawStatus = document.getElementById('raw-status');
    var activeCat = 'all';
    var expanded = false;
    var limit = rawToggle ? parseInt(rawToggle.getAttribute('data-limit') || '24', 10) : 24;

    function updateRawList() {{
      if (!rawRows.length) return;
      var q = rawInput ? rawInput.value.trim().toLowerCase() : '';
      var filtering = activeCat !== 'all' || q !== '';
      var matched = 0;
      var shown = 0;
      rawRows.forEach(function (row) {{
        var cat = row.getAttribute('data-raw-cat') || '';
        var blob = row.getAttribute('data-raw-search') || '';
        var ok = (activeCat === 'all' || cat === activeCat) && (q === '' || blob.indexOf(q) !== -1);
        row.classList.toggle('is-hidden', !ok);
        if (ok) {{
          matched++;
          var collapse = !filtering && !expanded && matched > limit;
          row.classList.toggle('is-collapsed', collapse);
          if (!collapse) shown++;
        }} else {{
          row.classList.remove('is-collapsed');
        }}
      }});
      if (rawToggle) {{
        rawToggle.style.display = filtering || matched <= limit ? 'none' : '';
        rawToggle.textContent = expanded ? '收起部分条目' : '展开全部 ' + matched + ' 条';
      }}
      if (rawStatus) {{
        rawStatus.textContent = filtering
          ? '命中 ' + matched + ' / ' + rawRows.length + ' 条'
          : '当前显示 ' + shown + ' / ' + matched + ' 条';
      }}
    }}

    rawPills.forEach(function (pill) {{
      pill.addEventListener('click', function () {{
        activeCat = pill.getAttribute('data-raw-cat') || 'all';
        rawPills.forEach(function (p) {{ p.classList.remove('is-active'); }});
        pill.classList.add('is-active');
        updateRawList();
      }});
    }});
    if (rawInput) rawInput.addEventListener('input', updateRawList);
    if (rawToggle) {{
      rawToggle.addEventListener('click', function () {{
        expanded = !expanded;
        updateRawList();
      }});
    }}
  }})();
</script>
</body>
</html>
"""


def render_archive_index_html(
    entries: list[dict[str, Any]],
    latest_href: str = "latest-briefing.html",
    show_aihot_link: bool = True,
    research_href: str | None = None,
    theme: str = "minimal",
) -> str:
    """Render the historical archive page (index.html / archive.html)."""
    if theme == "minimal":
        from ai_radar.html_minimal import render_minimal_archive

        return render_minimal_archive(entries, latest_href=latest_href, research_href=research_href)
    latest_date = entries[0]["date"] if entries else "暂无"
    latest_btn = (
        f'<a class="btn" href="{html.escape(latest_href)}">阅读最新一期 ({html.escape(latest_date)})</a>'
        if entries
        else '<button class="btn" type="button" disabled>暂无已归档早报</button>'
    )
    research_nav = (
        f'<a href="{html.escape(research_href)}">30天调研</a>'
        if research_href
        else ""
    )
    aihot_nav = (
        '<a href="https://aihot.news/" target="_blank" rel="noopener noreferrer">aihot.news ↗</a>'
        if show_aihot_link
        else ""
    )

    rows_html: list[str] = []
    for entry in entries:
        d = html.escape(str(entry["date"]))
        cnt = int(entry.get("curated_count", 0) or 0)
        ov = html.escape(str(entry.get("overview", "")))
        raw_link = (
            f'<a class="btn btn-line btn-sm" href="{d}-raw.md">原始素材</a>'
            if entry.get("has_raw")
            else '<button class="btn btn-line btn-sm" type="button" disabled>无原始文件</button>'
        )
        rows_html.append(
            f'<li class="archive-row" data-search="{d} {ov.lower()}">'
            f'<span class="date num">{d}</span>'
            f'<span class="count num">{cnt} 条精选</span>'
            f'<span class="sum">{ov}</span>'
            f'<span class="acts"><a class="btn btn-sm" href="{d}-briefing.html">阅读本期</a>{raw_link}</span>'
            f"</li>"
        )

    body_list = (
        f'<ol class="archive-list">{"".join(rows_html)}</ol>'
        if rows_html
        else '<p class="quiet-box muted">尚无已生成的早报。</p>'
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI Radar 往期归档</title>
<style>{_SWISS_CSS}</style>
</head>
<body>
<div class="overlay grid" aria-hidden="true"></div>

<header class="top grid">
  <div class="brand">AI RADAR · 往期归档</div>
  <div class="meta muted num">共收录 {len(entries)} 期 ｜ 最新一期：{html.escape(latest_date)}</div>
  <nav aria-label="归档导航"><a href="{html.escape(latest_href)}">最新一期</a><a href="#archive">全部期数</a>{research_nav}{aihot_nav}</nav>
</header>

<main>
  <section class="hero grid" aria-labelledby="title">
    <div class="index red num">00</div>
    <h1 id="title" class="reveal" style="--i:0">早报<br>归档<span class="en">AI Radar Daily Archive</span></h1>
    <div class="disc" aria-hidden="true"></div>
    <p class="sub reveal" style="--i:1">每天 10 分钟，按日沉淀可回溯的 AI 情报与实操工具库。</p>
    <p class="when reveal" style="--i:2"><b class="num">{html.escape(latest_date)}</b><span class="muted">纯静态单文件 · 本地双击即开</span></p>
    <div class="cta reveal" style="--i:3">
      {latest_btn}
      <a class="btn btn-line btn-sm" href="#archive">浏览全部期数</a>
    </div>
  </section>

  <section id="archive" class="band grid" aria-labelledby="h-arch">
    <div class="index red num">01</div>
    <div class="archive-search">
      <label class="note" for="q"><b>按日期或关键词检索归档：</b></label>
      <input id="q" class="input-box" type="search" placeholder="输入日期（如 2026-11）或关键词（如 Google / AutoClip）">
    </div>
    {body_list}
  </section>
</main>

<footer class="foot grid">
  <p class="note">AI Radar 归档索引 · 风格：瑞士国际主义</p>
  <p class="note muted">按 <b>G</b> 显示 / 隐藏 12 栏网格</p>
</footer>

<script>
{_GRID_SCRIPT}
  (function () {{
    var input = document.getElementById('q');
    var rows = document.querySelectorAll('.archive-row');
    if (!input) return;
    input.addEventListener('input', function () {{
      var q = input.value.trim().toLowerCase();
      rows.forEach(function (row) {{
        var text = (row.getAttribute('data-search') || '').toLowerCase();
        row.classList.toggle('is-hidden', q !== '' && text.indexOf(q) === -1);
      }});
    }});
  }})();
</script>
</body>
</html>
"""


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


def _render_empty_pages_landing(daily_dir: Path) -> str:
    has_raw = (daily_dir / "latest-raw.md").exists()
    raw_btn = (
        '<a class="btn" href="latest-raw.md">查看最新原始抓取 (latest-raw.md)</a>'
        if has_raw
        else '<button class="btn" type="button" disabled>尚无抓取记录</button>'
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI Radar · 等待首次早报生成</title>
<style>{_SWISS_CSS}</style>
</head>
<body>
<div class="overlay grid" aria-hidden="true"></div>
<header class="top grid">
  <div class="brand">AI RADAR · 每日情报</div>
  <div class="meta muted num">GitHub Pages 部署就绪</div>
  <nav aria-label="导航"><a href="archive.html">往期归档</a><a href="https://aihot.news/" target="_blank" rel="noopener noreferrer">aihot.news ↗</a></nav>
</header>
<main>
  <section class="hero grid" aria-labelledby="title">
    <div class="index red num">00</div>
    <h1 id="title" class="reveal" style="--i:0">AI 每日<br>情报<span class="en">Waiting for First Briefing</span></h1>
    <div class="disc" aria-hidden="true"></div>
    <p class="sub reveal" style="--i:1">静态站点已就绪。请在仓库 Secrets 中配置 <code>LLM_API_KEY</code>、<code>LLM_BASE_URL</code> 与 <code>LLM_MODEL</code>，并手动触发一次 Run workflow 生成首期中文早报。</p>
    <div class="cta reveal" style="--i:3">
      {raw_btn}
      <a class="btn btn-line btn-sm" href="archive.html">查看归档页</a>
    </div>
  </section>
</main>
<footer class="foot grid">
  <p class="note">AI Radar · 瑞士国际主义风格</p>
  <p class="note muted">按 <b>G</b> 显示 / 隐藏 12 栏网格</p>
</footer>
<script>{_GRID_SCRIPT}</script>
</body>
</html>
"""


def _discover_research_entries(monthly_dir: Path) -> list[tuple[str, BriefingDocument]]:
    if not monthly_dir.is_dir():
        return []
    docs_by_stem: dict[str, BriefingDocument] = {}
    for json_path in sorted(monthly_dir.glob("????-??-research.json")):
        stem = json_path.name.removesuffix("-research.json")
        try:
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            doc = BriefingDocument.from_dict(payload)
            docs_by_stem[stem] = doc
        except (OSError, ValueError, TypeError):
            continue

    for md_path in sorted(monthly_dir.glob("????-??-research.md")):
        stem = md_path.name.removesuffix("-research.md")
        if stem in docs_by_stem:
            continue
        try:
            doc = parse_briefing_markdown(
                md_path.read_text(encoding="utf-8"),
                fallback_date=f"{stem}-01",
            )
            docs_by_stem[stem] = doc
        except OSError:
            continue

    return [(stem, docs_by_stem[stem]) for stem in sorted(docs_by_stem.keys(), reverse=True)]


def build_research_html(
    input_path: Path,
    monthly_dir: Path | None = None,
) -> tuple[Path, Path, Path]:
    """Build monthly research JSON, dated HTML, and latest-research.html."""
    resolved_input = input_path.resolve()
    target_dir = (monthly_dir or resolved_input.parent).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    stem = resolved_input.name.removesuffix("-research.md").removesuffix("-research.json")
    raw_text = resolved_input.read_text(encoding="utf-8")
    if resolved_input.suffix.lower() == ".json":
        doc = BriefingDocument.from_dict(json.loads(raw_text))
    else:
        doc = parse_briefing_markdown(raw_text, fallback_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"))

    json_path = target_dir / f"{stem}-research.json"
    _atomic_write_text(json_path, json.dumps(doc.to_dict(), ensure_ascii=False, indent=2) + "\n")

    raw_items = _load_raw_items_for_date(target_dir, stem)
    rendered_html = render_briefing_html(
        doc,
        archive_href="archive.html",
        research_href="research.html",
        raw_items=raw_items,
        page_title_prefix="AI Radar 30天深度调研",
        brand_label="AI RADAR · 30天深度调研",
        hero_title_html='30天深度<br>调研<span class="en">30-Day AI Intelligence Research</span>',
        raw_href=f"{stem}-research-raw.md",
        raw_section_title="过去 30 天高信号全量素材速览",
    )
    dated_html = target_dir / f"{stem}-research.html"
    latest_html = target_dir / "latest-research.html"
    _atomic_write_text(dated_html, rendered_html)
    _atomic_write_text(latest_html, rendered_html)
    return json_path, dated_html, latest_html


def publish_pages_site(
    daily_dir: Path,
    publish_dir: Path,
    monthly_dir: Path | None = None,
) -> tuple[Path, Path]:
    """Assemble a GitHub Pages root directory where index.html is the latest briefing."""
    src_dir = daily_dir.resolve()
    out_dir = publish_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(out_dir / ".nojekyll", "")

    for raw_file in src_dir.glob("*-raw.md"):
        shutil.copy2(raw_file, out_dir / raw_file.name)
    latest_report = src_dir / "latest-report.json"
    if latest_report.is_file():
        shutil.copy2(latest_report, out_dir / "latest-report.json")

    resolved_monthly = (monthly_dir or (src_dir.parent / "monthly")).resolve()
    research_entries = _discover_research_entries(resolved_monthly)
    research_href = "research.html" if research_entries else None

    if resolved_monthly.is_dir():
        for m_raw in resolved_monthly.glob("????-??-raw.md"):
            stem = m_raw.name.removesuffix("-raw.md")
            shutil.copy2(m_raw, out_dir / f"{stem}-research-raw.md")

    for idx, (stem, r_doc) in enumerate(research_entries):
        r_raw_items = _load_raw_items_for_date(resolved_monthly, stem)
        r_html = render_briefing_html(
            r_doc,
            archive_href="archive.html",
            research_href="research.html",
            raw_items=r_raw_items,
            page_title_prefix="AI Radar 30天深度调研",
            brand_label="AI RADAR · 30天深度调研",
            hero_title_html='30天深度<br>调研<span class="en">30-Day AI Intelligence Research</span>',
            raw_href=f"{stem}-research-raw.md",
            raw_section_title="过去 30 天高信号全量素材速览",
        )
        _atomic_write_text(out_dir / f"{stem}-research.html", r_html)
        if idx == 0:
            _atomic_write_text(out_dir / "research.html", r_html)

    archive_docs = _discover_archive_docs(src_dir)
    all_dates = [d.date for d in archive_docs]

    def _prev_date_for(cur_date: str) -> str | None:
        try:
            idx = all_dates.index(cur_date)
        except ValueError:
            return None
        return all_dates[idx + 1] if idx + 1 < len(all_dates) else None

    # Month backfills (state/backfill/YYYY-MM) are published as-is under site/backfill/YYYY-MM/.
    backfill_href = None
    bf = _latest_backfill(src_dir)
    if bf is not None:
        for f in bf.rglob("*"):
            if f.is_file() and f.suffix in (".html", ".md") :
                dest = out_dir / "backfill" / bf.name / f.relative_to(bf)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dest)
        backfill_href = f"backfill/{bf.name}/index.html"

    archive_entries = [_archive_entry(d, src_dir) for d in archive_docs]

    archive_path = out_dir / "archive.html"
    _atomic_write_text(
        archive_path,
        render_archive_index_html(
            archive_entries,
            latest_href="index.html",
            research_href=research_href,
        ),
    )

    index_path = out_dir / "index.html"
    if not archive_docs:
        _atomic_write_text(index_path, _render_empty_pages_landing(src_dir))
        return index_path, archive_path

    for idx, arch_doc in enumerate(archive_docs):
        rendered_html = _render_day(
            arch_doc,
            src_dir,
            prev_date=_prev_date_for(arch_doc.date),
            archive_href="archive.html",
            research_href=research_href,
            backfill_href=backfill_href,
        )
        _atomic_write_text(out_dir / f"{arch_doc.date}-briefing.html", rendered_html)
        if idx == 0:
            _atomic_write_text(index_path, rendered_html)
            _atomic_write_text(out_dir / "latest-briefing.html", rendered_html)

    return index_path, archive_path


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-radar-html",
        description="Render daily AI Radar briefing Markdown/JSON into Swiss International Style HTML.",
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

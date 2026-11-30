"""Single-page changelogs / release notes without RSS (Gemini API, Claude platform, OpenAI devs).

The page is reduced to text blocks; every block that starts with a date ("November 21, 2026",
"2026-11-21", "Nov 21, 2026") opens a new entry, and the following blocks become its summary.
"""

from __future__ import annotations

from datetime import datetime, timezone
import html as html_lib
from html.parser import HTMLParser
import re

from ai_radar.config import AppConfig
from ai_radar.http_client import fetch_text
from ai_radar.models import RadarItem, SourceConfig, canonicalize_url, make_item_key, strip_html

_BLOCK_TAGS = {"h1", "h2", "h3", "h4", "h5", "p", "li", "div", "section", "article", "time", "tr", "dt", "dd"}
_SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header", "button"}
_MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|november|december|"
    "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)
_DATE_RE = re.compile(
    rf"^(?:(?P<iso>\d{{4}}-\d{{2}}-\d{{2}})|(?P<md>(?:{_MONTHS})\.?\s+\d{{1,2}},\s*\d{{4}}))\b",
    re.IGNORECASE,
)


_MONTH_YEAR_RE = re.compile(rf"^(?P<m>{_MONTHS})\.?,?\s+(?P<y>\d{{4}})$", re.IGNORECASE)
_MONTH_DAY_RE = re.compile(rf"^(?P<m>{_MONTHS})\.?\s+(?P<d>\d{{1,2}})$", re.IGNORECASE)
_MD_DATE_HEADING_RE = re.compile(
    rf"^#{{1,4}}\s*((?:{_MONTHS})\.?\s+\d{{1,2}},\s*\d{{4}}|\d{{4}}-\d{{2}}-\d{{2}})",
    re.IGNORECASE | re.MULTILINE,
)
_MD_NOISE_RE = re.compile(r"\{%.*?%\}|\[([^\]]*)\]\([^)]*\)|[*`#]")


def _month_num(name: str) -> int | None:
    for fmt in ("%B", "%b"):
        try:
            return datetime.strptime(name[:3] if fmt == "%b" else name, fmt).month
        except ValueError:
            continue
    return None


class _TextBlocks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[str] = []
        self._buf: list[str] = []
        self._skip = 0

    def _flush(self) -> None:
        text = " ".join("".join(self._buf).split())
        if text:
            self.blocks.append(text)
        self._buf = []

    def handle_starttag(self, tag, attrs):  # type: ignore[override]
        if tag in _SKIP_TAGS:
            self._skip += 1
        elif tag in _BLOCK_TAGS or tag == "br":
            self._flush()

    def handle_endtag(self, tag):  # type: ignore[override]
        if tag in _SKIP_TAGS and self._skip:
            self._skip -= 1
        elif tag in _BLOCK_TAGS:
            self._flush()

    def handle_data(self, data):  # type: ignore[override]
        if not self._skip:
            self._buf.append(data)


def _parse_date(text: str) -> datetime | None:
    m = _DATE_RE.match(text.strip())
    if not m:
        return None
    raw = m.group("iso") or m.group("md")
    raw = raw.replace("Sept", "Sep").replace(".", "")
    for fmt in ("%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%B %d,%Y", "%b %d,%Y"):
        try:
            return datetime.strptime(raw, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def parse_changelog_text(blocks: list[str]) -> list[tuple[datetime, str]]:
    """Group text blocks under date headings -> [(date, body_text)] in page order."""
    entries: list[tuple[datetime, list[str]]] = []
    context_year: int | None = None
    for block in blocks:
        date = _parse_date(block) if len(block) <= 60 else None
        if date is None and len(block) <= 20:
            my = _MONTH_YEAR_RE.match(block)
            if my:
                context_year = int(my.group("y"))
                continue
            md = _MONTH_DAY_RE.match(block)
            month = _month_num(md.group("m")) if md else None
            if md and context_year and month:
                try:
                    date = datetime(context_year, month, int(md.group("d")), tzinfo=timezone.utc)
                except ValueError:
                    date = None
        if date is not None:
            entries.append((date, []))
            rest = _DATE_RE.sub("", block, count=1).strip(" -:·|")
            if rest:
                entries[-1][1].append(rest)
        elif entries and len(" ".join(entries[-1][1])) < 1200:
            if block not in entries[-1][1]:
                entries[-1][1].append(block)
    merged: dict[str, tuple[datetime, list[str]]] = {}
    for date, body in entries:
        key = date.strftime("%Y-%m-%d")
        if key in merged:
            merged[key][1].extend(b for b in body if b not in merged[key][1])
        else:
            merged[key] = (date, list(body))
    return [(d, " ".join(b)) for d, b in merged.values() if b]


def parse_markdown_changelog(text: str) -> list[tuple[datetime, str]]:
    """Fallback for pages that embed the changelog as Markdown ('## November 2, 2026')."""
    matches = list(_MD_DATE_HEADING_RE.finditer(text))
    out: list[tuple[datetime, str]] = []
    for i, m in enumerate(matches):
        date = _parse_date(m.group(1))
        if date is None:
            continue
        end = matches[i + 1].start() if i + 1 < len(matches) else min(len(text), m.end() + 3000)
        body = _MD_NOISE_RE.sub(lambda mm: mm.group(1) or "", text[m.end() : end])
        body = " ".join(strip_html(body, max_len=0).split())
        if body:
            out.append((date, body[:1200]))
    return out


def fetch(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    html_text = fetch_text(source.url, headers=source.headers or None, timeout=config.http_timeout)
    parser = _TextBlocks()
    parser.feed(html_text or "")
    parser.close()
    entries = parse_changelog_text(parser.blocks)
    if not entries:
        entries = parse_markdown_changelog(html_lib.unescape(html_text or ""))

    items: list[RadarItem] = []
    for date, body in entries:
        day = date.strftime("%Y-%m-%d")
        url = f"{source.url}#{day}"
        canonical = f"{canonicalize_url(source.url)}#{day}"
        items.append(
            RadarItem(
                item_key=make_item_key(canonical, f"{source.id}:{day}"),
                canonical_url=canonical,
                source_id=source.id,
                source_name=source.name,
                section=source.section,
                group=source.group,
                title=f"{source.group or source.name} 更新 · {day}",
                url=url,
                published_at=date,
                summary=strip_html(body, max_len=600),
            )
        )
    return items

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

from ai_radar.config import AppConfig
from ai_radar.http_client import fetch_text
from ai_radar.models import (
    RadarItem,
    SourceConfig,
    canonicalize_url,
    make_item_key,
    parse_datetime,
    strip_html,
)

_SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header"}
_HEADING_TAGS = {"h1", "h2", "h3", "h4"}
_NAV_PATH_EXACT = {
    "/",
    "/blog",
    "/changelog",
    "/docs",
    "/docs/changelog",
    "/pricing",
    "/login",
    "/signin",
    "/signup",
    "/privacy",
    "/terms",
    "/support",
    "/download",
    "/about",
    "/contact",
}
_UTILITY_SUFFIXES = (".xml", ".rss", ".atom", ".json", ".svg", ".png", ".jpg", ".webp")
_SKIP_TITLE_PREFIXES = ("redirecting from ", "rss feed", "atom feed")


@dataclass
class _ArticleDraft:
    href: str = ""
    title_parts: list[str] = field(default_factory=list)
    link_parts: list[str] = field(default_factory=list)
    summary_parts: list[str] = field(default_factory=list)
    time_value: str = ""


class _LightHTMLParser(HTMLParser):
    """Lightweight stdlib HTMLParser for blog and changelog pages."""

    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self._skip_depth = 0
        self._article_depth = 0
        self._current_article: _ArticleDraft | None = None
        self.articles: list[_ArticleDraft] = []

        self._in_heading = False
        self._heading_parts: list[str] = []

        self._in_link = False
        self._link_href = ""
        self._link_parts: list[str] = []
        self.standalone_links: list[tuple[str, str, str]] = []

        self._in_time = False
        self._time_datetime = ""
        self._time_parts: list[str] = []
        self._last_time = ""

        self._in_p = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if tag in _SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return

        if tag == "article":
            if self._article_depth == 0:
                self._current_article = _ArticleDraft()
            self._article_depth += 1
        elif tag in _HEADING_TAGS:
            self._in_heading = True
            self._heading_parts = []
        elif tag == "a":
            self._in_link = True
            self._link_href = attr_map.get("href", "").strip()
            self._link_parts = []
        elif tag == "time":
            self._in_time = True
            self._time_datetime = attr_map.get("datetime", "").strip()
            self._time_parts = []
        elif tag == "p":
            self._in_p = True

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            if self._skip_depth > 0:
                self._skip_depth -= 1
            return
        if self._skip_depth > 0:
            return

        if tag == "time" and self._in_time:
            self._in_time = False
            time_val = self._time_datetime or "".join(self._time_parts).strip()
            if time_val:
                self._last_time = time_val
                if self._current_article is not None and not self._current_article.time_value:
                    self._current_article.time_value = time_val
        elif tag in _HEADING_TAGS and self._in_heading:
            self._in_heading = False
            heading_text = " ".join("".join(self._heading_parts).split())
            if heading_text and self._current_article is not None and not self._current_article.title_parts:
                self._current_article.title_parts.append(heading_text)
        elif tag == "a" and self._in_link:
            self._in_link = False
            link_text = " ".join("".join(self._link_parts).split())
            href = self._link_href
            if href and not href.startswith(("#", "javascript:", "mailto:", "tel:")):
                resolved = urljoin(self.base_url, href)
                if self._current_article is not None:
                    if not self._current_article.href:
                        self._current_article.href = resolved
                    if link_text:
                        self._current_article.link_parts.append(link_text)
                elif link_text:
                    self.standalone_links.append((resolved, link_text, self._last_time))
            self._link_href = ""
            self._link_parts = []
        elif tag == "p":
            self._in_p = False
        elif tag == "article" and self._article_depth > 0:
            self._article_depth -= 1
            if self._article_depth == 0 and self._current_article is not None:
                self.articles.append(self._current_article)
                self._current_article = None

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_time:
            self._time_parts.append(data)
        if self._in_heading:
            self._heading_parts.append(data)
        if self._in_link:
            self._link_parts.append(data)
        if self._in_p and self._current_article is not None and not self._in_heading:
            self._current_article.summary_parts.append(data)


def _is_meaningful_entry_url(url: str, source_url: str) -> bool:
    parsed = urlparse(url)
    source_parsed = urlparse(source_url)
    if parsed.scheme not in ("http", "https"):
        return False
    if parsed.netloc.lower() != source_parsed.netloc.lower():
        return False
    path = parsed.path.rstrip("/") or "/"
    path_lower = path.lower()
    if path_lower.endswith(_UTILITY_SUFFIXES):
        return False
    source_path = source_parsed.path.rstrip("/") or "/"
    if path in _NAV_PATH_EXACT or path == source_path:
        return bool(parsed.fragment)
    return True


def _is_noise_title(title: str) -> bool:
    lowered = title.strip().lower()
    return any(lowered.startswith(prefix) for prefix in _SKIP_TITLE_PREFIXES)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:64] or "entry"


def fetch(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    """Lightweight HTML extractor for Antigravity blog/changelog pages."""
    html_text = fetch_text(source.url, headers=source.headers or None, timeout=config.http_timeout)
    if not html_text or not html_text.strip():
        return []

    parser = _LightHTMLParser(source.url)
    parser.feed(html_text)
    parser.close()

    items: list[RadarItem] = []
    seen_canonical: set[str] = set()

    for article in parser.articles:
        title = strip_html(" ".join(article.title_parts) or " ".join(article.link_parts), max_len=240)
        if not title or len(title) < 4 or _is_noise_title(title):
            continue

        if article.href and _is_meaningful_entry_url(article.href, source.url):
            url = article.href
            canonical = canonicalize_url(url)
            item_key = make_item_key(canonical, fallback_id=title)
        else:
            slug = _slugify(title)
            url = f"{source.url}#{slug}"
            canonical = f"{canonicalize_url(source.url)}#{slug}"
            item_key = make_item_key(canonical, fallback_id=f"{source.id}:{slug}")

        if canonical in seen_canonical:
            continue
        seen_canonical.add(canonical)

        summary = strip_html(" ".join(article.summary_parts), max_len=400)
        published_at = parse_datetime(article.time_value) if article.time_value else None

        items.append(
            RadarItem(
                item_key=item_key,
                canonical_url=canonical,
                source_id=source.id,
                source_name=source.name,
                section=source.section,
                group=source.group,
                title=title,
                url=url,
                published_at=published_at,
                summary=summary,
            )
        )

    if not items:
        for resolved_url, link_text, last_time in parser.standalone_links:
            if not _is_meaningful_entry_url(resolved_url, source.url):
                continue
            title = strip_html(link_text, max_len=240)
            if not title or len(title) < 6 or _is_noise_title(title):
                continue
            canonical = canonicalize_url(resolved_url)
            if canonical in seen_canonical:
                continue
            seen_canonical.add(canonical)
            items.append(
                RadarItem(
                    item_key=make_item_key(canonical, fallback_id=title),
                    canonical_url=canonical,
                    source_id=source.id,
                    source_name=source.name,
                    section=source.section,
                    group=source.group,
                    title=title,
                    url=resolved_url,
                    published_at=parse_datetime(last_time) if last_time else None,
                )
            )

    return items

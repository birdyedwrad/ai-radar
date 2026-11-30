from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import urljoin

from ai_radar.config import AppConfig
from ai_radar.http_client import fetch_text
from ai_radar.models import (
    RadarItem,
    SourceConfig,
    canonicalize_url,
    make_item_key,
    parse_datetime,
    strip_html,
    strip_sponsor_text,
)

_DC_NS = "http://purl.org/dc/elements/1.1/"
_CONTENT_NS = "http://purl.org/rss/1.0/modules/content/"
_MEDIA_NS = "http://search.yahoo.com/mrss/"
_YT_NS = "http://www.youtube.com/xml/schemas/2015"

_INVALID_XML_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
_UNESCAPED_AMP_RE = re.compile(r"&(?!(?:[a-zA-Z][a-zA-Z0-9]*|#\d+|#x[0-9a-fA-F]+);)")


def _local_name(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _element_text(elem: ET.Element | None) -> str:
    if elem is None:
        return ""
    return "".join(elem.itertext()).strip()


def _find_child(parent: ET.Element, local_name: str, namespace: str | None = None) -> ET.Element | None:
    for child in parent:
        if namespace is not None:
            if child.tag == f"{{{namespace}}}{local_name}":
                return child
        elif _local_name(child.tag) == local_name:
            return child
    return None


def _find_child_text(parent: ET.Element, candidates: tuple[tuple[str | None, str], ...]) -> str:
    for namespace, local_name in candidates:
        child = _find_child(parent, local_name, namespace=namespace)
        text = _element_text(child)
        if text:
            return text
        if namespace is not None:
            # Fallback to local-name match if feed uses non-standard namespace URI.
            fallback_child = _find_child(parent, local_name, namespace=None)
            text = _element_text(fallback_child)
            if text:
                return text
    return ""


def _parse_xml_root(xml_text: str) -> ET.Element:
    cleaned = xml_text.lstrip("\ufeff \t\r\n")
    try:
        return ET.fromstring(cleaned)
    except ET.ParseError:
        sanitized = _INVALID_XML_CHARS_RE.sub("", cleaned)
        sanitized = _UNESCAPED_AMP_RE.sub("&amp;", sanitized)
        return ET.fromstring(sanitized)


def _extract_tags(entry: ET.Element) -> list[str]:
    tags: list[str] = []
    seen: set[str] = set()
    for child in entry:
        if _local_name(child.tag) != "category":
            continue
        term = (child.attrib.get("term") or child.attrib.get("label") or _element_text(child)).strip()
        if term and term.lower() not in seen:
            seen.add(term.lower())
            tags.append(term)
    return tags


def _extract_atom_link(entry: ET.Element, base_url: str) -> str:
    fallback_href = ""
    for child in entry:
        if _local_name(child.tag) != "link":
            continue
        href = (child.attrib.get("href") or _element_text(child)).strip()
        if not href:
            continue
        rel = (child.attrib.get("rel") or "alternate").strip().lower()
        if rel == "alternate":
            return urljoin(base_url, href)
        if not fallback_href:
            fallback_href = urljoin(base_url, href)
    return fallback_href


def _extract_rss_link(item_el: ET.Element, base_url: str) -> str:
    link = _find_child_text(item_el, ((None, "link"),))
    if link:
        return urljoin(base_url, link)
    guid_el = _find_child(item_el, "guid")
    if guid_el is not None:
        is_permalink = (guid_el.attrib.get("isPermaLink") or "true").strip().lower()
        guid_text = _element_text(guid_el)
        if is_permalink != "false" and guid_text.startswith(("http://", "https://")):
            return guid_text
    return ""


def _parse_int(value: str | None) -> int | str | None:
    if value is None:
        return None
    stripped = value.strip()
    if not stripped:
        return None
    try:
        return int(stripped)
    except ValueError:
        return stripped


def _extract_media_extra(entry: ET.Element) -> tuple[str, dict[str, Any]]:
    """Extract media:description and YouTube/media metadata from an entry."""
    extra: dict[str, Any] = {}
    media_description = ""

    video_id = _find_child_text(entry, ((_YT_NS, "videoId"),))
    if video_id:
        extra["video_id"] = video_id
    channel_id = _find_child_text(entry, ((_YT_NS, "channelId"),))
    if channel_id:
        extra["channel_id"] = channel_id

    for elem in entry.iter():
        lname = _local_name(elem.tag)
        if lname == "description" and elem.tag.startswith(f"{{{_MEDIA_NS}}}") and not media_description:
            media_description = _element_text(elem)
        elif lname == "statistics":
            views = _parse_int(elem.attrib.get("views"))
            if views is not None:
                extra["views"] = views
        elif lname == "content" and "duration" in elem.attrib:
            duration = _parse_int(elem.attrib.get("duration"))
            if duration is not None:
                extra["duration_seconds"] = duration
        elif lname == "duration" and "seconds" in elem.attrib and "duration_seconds" not in extra:
            duration = _parse_int(elem.attrib.get("seconds"))
            if duration is not None:
                extra["duration_seconds"] = duration
        elif lname == "thumbnail" and elem.attrib.get("url") and "thumbnail_url" not in extra:
            extra["thumbnail_url"] = elem.attrib["url"].strip()

    return media_description, extra


def _parse_rss_item(item_el: ET.Element, source: SourceConfig) -> RadarItem | None:
    raw_title = _find_child_text(item_el, ((None, "title"), (_DC_NS, "title")))
    title = strip_html(raw_title, max_len=240)
    raw_summary = _find_child_text(
        item_el,
        ((_CONTENT_NS, "encoded"), (None, "description"), (None, "summary"), (None, "content")),
    )
    summary = strip_html(raw_summary, max_len=400) if raw_summary else ""
    if not title and summary:
        title = summary[:80].rstrip() + ("…" if len(summary) > 80 else "")
    if not title:
        return None

    url = _extract_rss_link(item_el, source.url)
    guid = _find_child_text(item_el, ((None, "guid"),))
    if not url:
        fallback_id = guid or title
        url = source.url
        canonical = canonicalize_url(source.url)
        item_key = make_item_key(canonical, fallback_id=f"{source.id}:{fallback_id}")
    else:
        canonical = canonicalize_url(url)
        item_key = make_item_key(canonical, fallback_id=guid or title)

    date_str = _find_child_text(
        item_el,
        ((None, "pubDate"), (_DC_NS, "date"), (None, "published"), (None, "updated"), (None, "date")),
    )
    published_at = parse_datetime(date_str)
    author = _find_child_text(item_el, ((_DC_NS, "creator"), (None, "author"), (None, "creator")))
    tags = _extract_tags(item_el)
    _, extra = _extract_media_extra(item_el)

    return RadarItem(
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
        author=author,
        tags=tags,
        extra=extra,
    )


def _parse_atom_entry(entry_el: ET.Element, source: SourceConfig) -> RadarItem | None:
    raw_title = _find_child_text(entry_el, ((None, "title"),))
    title = strip_html(raw_title, max_len=240)
    media_desc, extra = _extract_media_extra(entry_el)
    raw_summary = media_desc or _find_child_text(entry_el, ((None, "summary"), (None, "content")))
    if raw_summary and source.type == "youtube":
        raw_summary = strip_sponsor_text(strip_html(raw_summary, max_len=0))
    summary = strip_html(raw_summary, max_len=400) if raw_summary else ""
    if not title and summary:
        title = summary[:80].rstrip() + ("…" if len(summary) > 80 else "")
    if not title:
        return None

    url = _extract_atom_link(entry_el, source.url)
    if not url and extra.get("video_id"):
        url = f"https://www.youtube.com/watch?v={extra['video_id']}"

    entry_id = _find_child_text(entry_el, ((None, "id"),))
    if not url:
        url = source.url
        canonical = canonicalize_url(source.url)
        item_key = make_item_key(canonical, fallback_id=f"{source.id}:{entry_id or title}")
    else:
        canonical = canonicalize_url(url)
        item_key = make_item_key(canonical, fallback_id=entry_id or title)

    date_str = _find_child_text(
        entry_el,
        ((None, "published"), (None, "updated"), (_DC_NS, "date"), (None, "pubDate")),
    )
    published_at = parse_datetime(date_str)

    author = ""
    author_el = _find_child(entry_el, "author")
    if author_el is not None:
        author = _find_child_text(author_el, ((None, "name"),)) or _element_text(author_el)
    if not author:
        author = _find_child_text(entry_el, ((_DC_NS, "creator"),))

    tags = _extract_tags(entry_el)
    if "/shorts/" in url.lower() and "short" not in {t.lower() for t in tags}:
        tags.append("short")

    return RadarItem(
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
        author=author,
        tags=tags,
        extra=extra,
    )


def fetch(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    """Fetch and parse an RSS 2.0, RDF, or Atom/YouTube feed."""
    xml_text = fetch_text(source.url, headers=source.headers or None, timeout=config.http_timeout)
    root = _parse_xml_root(xml_text)

    items: list[RadarItem] = []
    entries = [el for el in root.iter() if _local_name(el.tag) == "entry"]
    if entries:
        for entry_el in entries:
            parsed = _parse_atom_entry(entry_el, source)
            if parsed is not None:
                items.append(parsed)
        return items

    rss_items = [el for el in root.iter() if _local_name(el.tag) == "item"]
    for item_el in rss_items:
        parsed = _parse_rss_item(item_el, source)
        if parsed is not None:
            items.append(parsed)
    return items

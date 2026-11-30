from __future__ import annotations

from ai_radar.config import AppConfig, matches_ai_keywords
from ai_radar.http_client import fetch_json
from ai_radar.models import (
    RadarItem,
    SourceConfig,
    canonicalize_url,
    make_item_key,
    parse_datetime,
    strip_html,
)


def fetch(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    """Fetch and filter Hacker News stories from the Algolia API."""
    payload = fetch_json(source.url, headers=source.headers or None, timeout=config.http_timeout)
    hits = payload.get("hits", []) if isinstance(payload, dict) else []
    if not isinstance(hits, list):
        return []

    items: list[RadarItem] = []
    for hit in hits:
        if not isinstance(hit, dict):
            continue

        points = int(hit.get("points") or 0)
        if points < source.min_points:
            continue

        object_id = str(hit.get("objectID") or hit.get("id") or "").strip()
        hn_url = f"https://news.ycombinator.com/item?id={object_id}" if object_id else source.url
        external_url = str(hit.get("url") or "").strip()
        url = external_url or hn_url

        title = str(hit.get("title") or hit.get("story_title") or "").strip()
        if not title:
            continue

        story_text_raw = str(hit.get("story_text") or hit.get("comment_text") or "")
        story_text_clean = strip_html(story_text_raw, max_len=2000) if story_text_raw else ""

        if source.ai_filter:
            filter_text = f"{title}\n{story_text_clean}\n{url}"
            if not matches_ai_keywords(filter_text, config.ai_keywords):
                continue

        summary = strip_html(story_text_raw, max_len=400) if story_text_raw else ""
        published_at = parse_datetime(hit.get("created_at") or hit.get("created_at_i"))
        num_comments = int(hit.get("num_comments") or 0)
        author = str(hit.get("author") or "").strip()
        tags = [str(tag) for tag in (hit.get("_tags") or []) if isinstance(tag, str) and tag.strip()]

        canonical = canonicalize_url(url)
        item_key = make_item_key(canonical, fallback_id=object_id or title)
        extra = {
            "points": points,
            "num_comments": num_comments,
            "hn_url": hn_url,
            "object_id": object_id,
        }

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
                author=author,
                tags=tags,
                extra=extra,
            )
        )

    return items

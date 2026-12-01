from __future__ import annotations

from ai_radar.config import AppConfig
from ai_radar.models import RadarItem, SourceConfig

from . import aihot, bilibili, changelog_page, github_search, hackernews, html_light, rss, showcase


def fetch_source(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    """Fetch and normalize items for a single configured source."""
    source_type = (source.type or "").strip().lower()
    if source_type == "aihot":
        return aihot.fetch(source, config)
    if source_type in ("rss", "youtube"):
        return rss.fetch(source, config)
    if source_type == "hackernews":
        return hackernews.fetch(source, config)
    if source_type == "github_search":
        return github_search.fetch(source, config)
    if source_type == "bilibili":
        return bilibili.fetch(source, config)
    if source_type == "showcase":
        return showcase.fetch(source, config)
    if source_type == "changelog_page":
        return changelog_page.fetch(source, config)
    if source_type == "html_light":
        return html_light.fetch(source, config)
    raise ValueError(f"Unsupported source type: {source.type!r} (source_id={source.id!r})")


__all__ = ["fetch_source"]

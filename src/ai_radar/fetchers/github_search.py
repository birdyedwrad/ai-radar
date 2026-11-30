"""GitHub Search API fetcher for emerging AI/Agent/MCP repositories."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
from typing import Any
from urllib.parse import urlencode

from ai_radar.config import AppConfig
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
    """Fetch newly created high-traction AI/agent repositories from GitHub Search API."""
    extra_cfg = source.extra or {}
    lookback_days = int(extra_cfg.get("lookback_days") or 7)
    since_date = (datetime.now(timezone.utc) - timedelta(days=max(1, lookback_days))).strftime(
        "%Y-%m-%d"
    )
    raw_query = str(
        extra_cfg.get("query")
        or f"(mcp OR \"claude code\" OR \"agent skill\" OR \"coding agent\") created:>{since_date} stars:>=50"
    )
    query = raw_query.replace("{since_date}", since_date)

    per_page = min(max(source.max_items or 15, 15), 30)
    params = urlencode(
        {
            "q": query,
            "sort": "stars",
            "order": "desc",
            "per_page": str(per_page),
        }
    )
    base_url = (source.url or "https://api.github.com/search/repositories").split("?", 1)[0]
    request_url = f"{base_url}?{params}"

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    github_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"
    if source.headers:
        headers.update(source.headers)

    payload = fetch_json(request_url, headers=headers, timeout=config.http_timeout)
    repos = payload.get("items", []) if isinstance(payload, dict) else []
    if not isinstance(repos, list):
        return []

    min_stars = int(extra_cfg.get("min_stars") or source.min_points or 0)
    items: list[RadarItem] = []
    for repo in repos:
        if not isinstance(repo, dict):
            continue

        stars = int(repo.get("stargazers_count") or 0)
        if stars < min_stars:
            continue

        full_name = str(repo.get("full_name") or repo.get("name") or "").strip()
        html_url = str(repo.get("html_url") or "").strip()
        if not full_name or not html_url:
            continue

        description = strip_html(str(repo.get("description") or ""), max_len=400)
        owner = repo.get("owner")
        author = str(owner.get("login") or "").strip() if isinstance(owner, dict) else ""
        published_at = parse_datetime(repo.get("created_at") or repo.get("pushed_at"))
        raw_topics = repo.get("topics") or []
        tags = [str(t).strip() for t in raw_topics if isinstance(t, str) and t.strip()][:5]

        language = str(repo.get("language") or "").strip()
        forks = int(repo.get("forks_count") or 0)
        extra: dict[str, Any] = {
            "stars": stars,
            "forks": forks,
        }
        if language:
            extra["language"] = language

        canonical = canonicalize_url(html_url)
        item_key = make_item_key(canonical, fallback_id=f"{source.id}:{full_name}")

        items.append(
            RadarItem(
                item_key=item_key,
                canonical_url=canonical,
                source_id=source.id,
                source_name=source.name,
                section=source.section,
                group=source.group or "GitHub Emerging",
                title=full_name,
                url=html_url,
                published_at=published_at,
                summary=description,
                author=author,
                tags=tags,
                extra=extra,
            )
        )

    return items

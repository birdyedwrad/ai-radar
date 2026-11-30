"""30-day deep AI research collector & synthesizer (separate from daily incremental cursor)."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys
import time
import urllib.error
from urllib.parse import urlencode
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ai_radar.config import AppConfig, load_config, matches_ai_keywords
from ai_radar.fetchers import fetch_source, hackernews
from ai_radar.html_renderer import build_research_html
from ai_radar.http_client import fetch_json, post_json
from ai_radar.models import RadarItem, SourceConfig, SourceRunResult, canonicalize_url, make_item_key, parse_datetime, strip_html
from ai_radar.providers.llm_provider import _extract_completion_text, _prepare_raw_for_llm
from ai_radar.providers.x_provider import _extract_tweet_list, _tweet_to_item
from ai_radar.renderer import _atomic_write_text, render_daily_markdown

_TWITTERAPI_IO_LIST_URL = "https://api.twitterapi.io/twitter/list/tweets"
_DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"


def _ensure_utc(dt: datetime | None) -> datetime:
    if dt is None:
        return datetime.min.replace(tzinfo=timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _resolve_tz(tz_name: str) -> ZoneInfo | timezone:
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return timezone.utc


def _tweet_engagement_score(item: RadarItem) -> float:
    extra = item.extra or {}
    likes = float(extra.get("likes") or 0)
    retweets = float(extra.get("retweets") or 0)
    bookmarks = float(extra.get("bookmarks") or 0)
    views = float(extra.get("views") or 0)
    return likes + 2.0 * retweets + 2.0 * bookmarks + (views / 200.0)


def _fetch_x_monthly(
    config: AppConfig,
    *,
    since_utc: datetime,
    max_pages: int = 100,
) -> tuple[list[RadarItem], SourceRunResult]:
    """Fetch up to max_pages of X list tweets over the lookback window without mutating daily state."""
    provider = (config.x_provider or "none").strip().lower()
    api_key = config.x_api_key.strip()
    list_id = config.x_list_id.strip()
    if provider in ("", "none", "off", "false") or not api_key or not list_id:
        return (
            [],
            SourceRunResult(
                source_id="x_monthly",
                source_name="X 30-Day List (twitterapi.io)",
                section="x",
                status="disabled",
            ),
        )

    started = time.monotonic()
    since_ts = int(since_utc.timestamp())
    headers = {"X-API-Key": api_key, "Accept": "application/json"}

    collected: list[RadarItem] = []
    seen_keys: set[str] = set()
    raw_count = 0
    cursor: str | None = None

    try:
        for page_idx in range(max(1, max_pages)):
            if page_idx > 0:
                time.sleep(0.25)
            params: dict[str, str] = {
                "listId": list_id,
                "includeReplies": "true" if config.x_include_replies else "false",
                "includeParentTweet": "true",
                "sinceTime": str(since_ts),
            }
            if cursor:
                params["cursor"] = cursor
            request_url = f"{_TWITTERAPI_IO_LIST_URL}?{urlencode(params)}"
            try:
                payload = fetch_json(request_url, headers=headers, timeout=config.http_timeout)
            except urllib.error.HTTPError as exc:
                if exc.code == 429 and collected:
                    break
                raise

            page_tweets = _extract_tweet_list(payload)
            if not page_tweets:
                break
            raw_count += len(page_tweets)

            page_has_recent = False
            for tweet in page_tweets:
                item = _tweet_to_item(tweet, provider_tag="twitterapi_io")
                if item is None:
                    continue
                if item.published_at is None or _ensure_utc(item.published_at) >= since_utc:
                    page_has_recent = True
                    if item.item_key not in seen_keys:
                        seen_keys.add(item.item_key)
                        collected.append(item)

            if not page_has_recent:
                break

            has_next = isinstance(payload, dict) and bool(payload.get("has_next_page"))
            next_cursor = payload.get("next_cursor") if isinstance(payload, dict) else None
            if not has_next or not next_cursor:
                break
            cursor = str(next_cursor)
    except Exception as exc:
        elapsed_ms = int((time.monotonic() - started) * 1000)
        return (
            collected,
            SourceRunResult(
                source_id="x_monthly",
                source_name="X 30-Day List (twitterapi.io)",
                section="x",
                status="warn" if collected else "error",
                fetched_count=raw_count,
                filtered_count=len(collected),
                elapsed_ms=elapsed_ms,
                error=f"{type(exc).__name__}: {exc}",
            ),
        )

    elapsed_ms = int((time.monotonic() - started) * 1000)
    return (
        collected,
        SourceRunResult(
            source_id="x_monthly",
            source_name="X 30-Day List (twitterapi.io)",
            section="x",
            status="ok",
            fetched_count=raw_count,
            filtered_count=len(collected),
            new_count=len(collected),
            elapsed_ms=elapsed_ms,
        ),
    )


def _select_balanced_x_items(
    items: list[RadarItem],
    *,
    per_author: int = 8,
    max_total: int = 100,
) -> list[RadarItem]:
    """Keep top-engagement tweets per author plus global leaders so prolific posters don't drown others."""
    by_author: dict[str, list[RadarItem]] = {}
    for item in items:
        by_author.setdefault(item.group or item.author or "X", []).append(item)

    pooled: list[RadarItem] = []
    seen_keys: set[str] = set()
    for author_items in by_author.values():
        ranked = sorted(
            author_items,
            key=lambda it: (_tweet_engagement_score(it), _ensure_utc(it.published_at)),
            reverse=True,
        )
        for item in ranked[:per_author]:
            if item.item_key not in seen_keys:
                seen_keys.add(item.item_key)
                pooled.append(item)

    global_ranked = sorted(
        pooled,
        key=lambda it: (_tweet_engagement_score(it), _ensure_utc(it.published_at)),
        reverse=True,
    )
    return global_ranked[:max_total]


def _fetch_github_monthly(config: AppConfig, days: int) -> tuple[list[RadarItem], SourceRunResult]:
    started = time.monotonic()
    since_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    query = (
        f'(mcp OR "claude code" OR "agent skill" OR "coding agent" OR antigravity OR "ai agent") '
        f"created:>{since_date} stars:>=200"
    )
    src = SourceConfig(
        id="github_monthly_breakout",
        name=f"GitHub {days}-Day Breakout AI/Agent Repos",
        type="github_search",
        url="https://api.github.com/search/repositories",
        section="community",
        group=f"GitHub {days} 天爆款开源项目",
        max_items=30,
        extra={"query": query, "lookback_days": days, "min_stars": 200},
    )
    try:
        items = fetch_source(src, config)
        return (
            items,
            SourceRunResult(
                source_id=src.id,
                source_name=src.name,
                section=src.section,
                status="ok",
                fetched_count=len(items),
                filtered_count=len(items),
                new_count=len(items),
                elapsed_ms=int((time.monotonic() - started) * 1000),
            ),
        )
    except Exception as exc:
        return (
            [],
            SourceRunResult(
                source_id=src.id,
                source_name=src.name,
                section=src.section,
                status="warn",
                elapsed_ms=int((time.monotonic() - started) * 1000),
                error=f"{type(exc).__name__}: {exc}",
            ),
        )


def _fetch_hn_monthly(config: AppConfig, since_utc: datetime) -> tuple[list[RadarItem], list[SourceRunResult]]:
    since_ts = int(since_utc.timestamp())
    specs = [
        (
            "hn_monthly_top",
            "Hacker News 30-Day Top AI",
            "Hacker News 30 天高赞讨论",
            f"https://hn.algolia.com/api/v1/search?tags=story&numericFilters=created_at_i>{since_ts},points>=150&hitsPerPage=40",
            150,
            20,
        ),
        (
            "hn_monthly_show",
            "Show HN 30-Day Top AI",
            "Show HN 30 天精选项目",
            f"https://hn.algolia.com/api/v1/search?tags=show_hn&numericFilters=created_at_i>{since_ts},points>=60&hitsPerPage=30",
            60,
            15,
        ),
    ]
    all_items: list[RadarItem] = []
    results: list[SourceRunResult] = []
    for sid, sname, group, url, min_pts, max_items in specs:
        started = time.monotonic()
        src = SourceConfig(
            id=sid,
            name=sname,
            type="hackernews",
            url=url,
            section="community",
            group=group,
            ai_filter=True,
            min_points=min_pts,
            max_items=max_items,
        )
        try:
            items = hackernews.fetch(src, config)[:max_items]
            all_items.extend(items)
            results.append(
                SourceRunResult(
                    source_id=sid,
                    source_name=sname,
                    section="community",
                    status="ok",
                    fetched_count=len(items),
                    filtered_count=len(items),
                    new_count=len(items),
                    elapsed_ms=int((time.monotonic() - started) * 1000),
                )
            )
        except Exception as exc:
            results.append(
                SourceRunResult(
                    source_id=sid,
                    source_name=sname,
                    section="community",
                    status="warn",
                    elapsed_ms=int((time.monotonic() - started) * 1000),
                    error=f"{type(exc).__name__}: {exc}",
                )
            )
    return all_items, results


def _fetch_tools_and_youtube_monthly(
    config: AppConfig,
    since_utc: datetime,
) -> tuple[list[RadarItem], list[SourceRunResult]]:
    target_sources = [s for s in config.sources if s.enabled and s.section in ("tools", "youtube")]
    items: list[RadarItem] = []
    results: list[SourceRunResult] = []

    def _run_one(src: SourceConfig) -> tuple[list[RadarItem], SourceRunResult]:
        started = time.monotonic()
        try:
            raw = fetch_source(src, config)
        except Exception as exc:
            return (
                [],
                SourceRunResult(
                    source_id=src.id,
                    source_name=src.name,
                    section=src.section,
                    status="warn",
                    elapsed_ms=int((time.monotonic() - started) * 1000),
                    error=f"{type(exc).__name__}: {exc}",
                ),
            )
        kept = [
            it
            for it in raw
            if (it.published_at is not None or not src.require_date)
            and (it.published_at is None or _ensure_utc(it.published_at) >= since_utc)
        ][: src.max_items]
        return (
            kept,
            SourceRunResult(
                source_id=src.id,
                source_name=src.name,
                section=src.section,
                status="ok",
                fetched_count=len(raw),
                filtered_count=len(kept),
                new_count=len(kept),
                elapsed_ms=int((time.monotonic() - started) * 1000),
            ),
        )

    with ThreadPoolExecutor(max_workers=max(1, min(config.max_workers, len(target_sources) or 1))) as pool:
        futures = [pool.submit(_run_one, s) for s in target_sources]
        for fut in as_completed(futures):
            src_items, src_res = fut.result()
            items.extend(src_items)
            results.append(src_res)

    return items, results


def _synthesize_monthly_research(
    config: AppConfig,
    raw_md_path: Path,
    monthly_dir: Path,
    month_stem: str,
    run_date: str,
    start_date: str,
    days: int,
) -> Path | None:
    provider = (config.llm_provider or "none").strip().lower()
    if provider in ("", "none", "off", "false"):
        return None
    if provider != "openai_compatible":
        raise ValueError(f"Unsupported LLM_PROVIDER: {config.llm_provider}")
    api_key = config.llm_api_key.strip()
    model = config.llm_model.strip()
    if not api_key or not model:
        raise ValueError("LLM_API_KEY and LLM_MODEL are required for monthly research synthesis")

    prompt_path = config.project_root / "prompts" / "monthly-research.md"
    system_prompt = prompt_path.read_text(encoding="utf-8").strip()

    base_url = (config.llm_base_url or _DEFAULT_OPENAI_BASE_URL).strip().rstrip("/")
    endpoint = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"

    raw_text = raw_md_path.read_text(encoding="utf-8")
    compact_raw = _prepare_raw_for_llm(raw_text, max_chars=46000)

    payload: dict[str, object] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"以下是截至 {run_date} 过去 {days} 天（{start_date} 至 {run_date}）的 AI Radar 全量调研原始素材。\n"
                    f"请严格遵守系统提示词中的结构与条数预算，输出《30 天 AI 深度调研报告》：\n\n"
                    f"{compact_raw}"
                ),
            },
        ],
        "temperature": 0.3,
        "max_tokens": 8192,
    }
    if "dashscope" in base_url.lower():
        payload["enable_thinking"] = False

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    timeout = max(240, int(config.http_timeout or 20))
    resp = post_json(endpoint, payload, headers=headers, timeout=timeout)
    research_md = _extract_completion_text(resp)

    monthly_dir.mkdir(parents=True, exist_ok=True)
    dated_md = monthly_dir / f"{month_stem}-research.md"
    latest_md = monthly_dir / "latest-research.md"
    _atomic_write_text(dated_md, research_md)
    _atomic_write_text(latest_md, research_md)
    build_research_html(dated_md, monthly_dir=monthly_dir)
    return dated_md


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-radar-monthly",
        description="Collect and synthesize a 30-day AI Radar deep research report.",
    )
    parser.add_argument("--days", type=int, default=30, help="Lookback window in days (default: 30).")
    parser.add_argument("--max-pages", type=int, default=100, help="Max X list pages to scan (default: 100).")
    parser.add_argument("--skip-llm", action="store_true", help="Only collect raw material without LLM synthesis.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    config = load_config()
    now_utc = datetime.now(timezone.utc)
    days = max(1, int(args.days))
    since_utc = now_utc - timedelta(days=days)

    tz = _resolve_tz(config.timezone_name)
    now_local = now_utc.astimezone(tz)
    run_date = now_local.strftime("%Y-%m-%d")
    start_date = (now_local - timedelta(days=days)).strftime("%Y-%m-%d")
    month_stem = now_local.strftime("%Y-%m")

    x_raw_items, x_res = _fetch_x_monthly(config, since_utc=since_utc, max_pages=args.max_pages)
    x_balanced = _select_balanced_x_items(x_raw_items, per_author=8, max_total=100)

    gh_items, gh_res = _fetch_github_monthly(config, days=days)
    hn_items, hn_results = _fetch_hn_monthly(config, since_utc=since_utc)
    ty_items, ty_results = _fetch_tools_and_youtube_monthly(config, since_utc=since_utc)

    # Order sections with highest-signal items first so HTML explorer & LLM see top items first.
    all_items = ty_items + gh_items + hn_items + x_balanced
    all_results = ty_results + [gh_res] + hn_results + [x_res]

    monthly_dir = config.data_dir / "monthly"
    monthly_dir.mkdir(parents=True, exist_ok=True)
    raw_md_text = render_daily_markdown(
        all_items,
        all_results,
        run_date=run_date,
        window_hours=days * 24,
        generated_at=now_utc,
    )
    dated_raw = monthly_dir / f"{month_stem}-raw.md"
    latest_raw = monthly_dir / "latest-research-raw.md"
    _atomic_write_text(dated_raw, raw_md_text)
    _atomic_write_text(latest_raw, raw_md_text)

    print(
        f"Monthly raw ready: {len(all_items)} items "
        f"(X raw={len(x_raw_items)} -> balanced={len(x_balanced)}, "
        f"GitHub={len(gh_items)}, HN={len(hn_items)}, Tools/YT={len(ty_items)})"
    )
    print(f"Raw output: {dated_raw}")

    if not args.skip_llm:
        try:
            out_md = _synthesize_monthly_research(
                config,
                raw_md_path=dated_raw,
                monthly_dir=monthly_dir,
                month_stem=month_stem,
                run_date=run_date,
                start_date=start_date,
                days=days,
            )
            if out_md is not None:
                print(f"Research briefing: {out_md}")
        except Exception as exc:
            print(f"[warn] Monthly LLM synthesis skipped due to error: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

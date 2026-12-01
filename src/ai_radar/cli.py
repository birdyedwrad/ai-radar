from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ai_radar.config import AppConfig, load_config, matches_ai_keywords
from ai_radar.fetchers import fetch_source
from ai_radar.models import RadarItem, SourceConfig, SourceRunResult
from ai_radar.providers.llm_provider import maybe_generate_briefing
from ai_radar.providers.x_official import fetch_official_items
from ai_radar.providers.x_provider import fetch_x_items, filter_and_rank_x_items
from ai_radar.repo_safety import enrich_and_filter_github_items
from ai_radar.renderer import render_daily_markdown, write_daily_outputs
from ai_radar.storage import RadarStorage

_BACKLOG_HOURS = 168
_OPTIONAL_PROVIDERS = frozenset({"x_provider", "x_official"})

_SECTION_PRIORITY: dict[str, int] = {
    "official_picks": 7,
    "official_posts": 6,
    "showcase": 6,
    "tools": 5,
    "big5": 5,
    "youtube": 4,
    "bilibili": 4,
    "x": 3,
    "tips_and_news": 2,
    "community": 1,
}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _resolve_timezone(tz_name: str) -> ZoneInfo | timezone:
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return timezone.utc


def _run_single_source(
    source: SourceConfig,
    config: AppConfig,
    now_utc: datetime,
    default_window_hours: int,
) -> tuple[list[RadarItem], SourceRunResult]:
    started = time.perf_counter()
    try:
        raw_items = fetch_source(source, config)
    except Exception as exc:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        status = "warn" if source.optional else "error"
        return [], SourceRunResult(
            source_id=source.id,
            source_name=source.name,
            section=source.section,
            status=status,
            elapsed_ms=elapsed_ms,
            error=f"{type(exc).__name__}: {exc}",
        )

    effective_hours = source.window_hours if source.window_hours is not None else default_window_hours
    cutoff = now_utc - timedelta(hours=max(1, effective_hours))

    filtered: list[RadarItem] = []
    for item in raw_items:
        if source.ai_filter and source.type != "hackernews":
            filter_blob = f"{item.title}\n{item.summary}\n{item.url}\n{' '.join(item.tags)}"
            if not matches_ai_keywords(filter_blob, config.ai_keywords):
                continue

        if item.published_at is None:
            if source.require_date:
                continue
        elif _ensure_utc(item.published_at) < cutoff:
            continue

        filtered.append(item)

    if source.max_items > 0:
        filtered = filtered[: source.max_items]

    note = ""
    if source.type == "github_search" or source.extra.get("github_enrich"):
        blocked = {str(o) for o in (source.extra.get("blocked_owners") or [])}
        filtered, dropped = enrich_and_filter_github_items(
            filtered, timeout=config.http_timeout, blocked_owners=blocked
        )
        if dropped:
            note = "已过滤可疑仓库: " + "; ".join(dropped)

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    return filtered, SourceRunResult(
        source_id=source.id,
        source_name=source.name,
        section=source.section,
        status="ok",
        fetched_count=len(raw_items),
        filtered_count=len(filtered),
        elapsed_ms=elapsed_ms,
        note=note,
    )


def _deduplicate_items(items: list[RadarItem]) -> list[RadarItem]:
    """Deduplicate items across sources by canonical_url keeping highest section priority."""
    best_by_url: dict[str, tuple[int, int, RadarItem]] = {}
    for idx, item in enumerate(items):
        key = item.canonical_url or item.item_key
        priority = _SECTION_PRIORITY.get(item.section, 0)
        existing = best_by_url.get(key)
        if existing is None:
            best_by_url[key] = (priority, idx, item)
            continue

        prev_priority, prev_idx, prev_item = existing
        if priority > prev_priority:
            best_by_url[key] = (priority, idx, item)
        elif priority == prev_priority and len(item.summary) > len(prev_item.summary):
            best_by_url[key] = (priority, prev_idx, item)

    ordered = sorted(best_by_url.values(), key=lambda pair: pair[1])
    return [pair[2] for pair in ordered]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-radar",
        description="Fetch and aggregate daily AI radar updates into Markdown + SQLite.",
    )
    parser.add_argument("--hours", type=int, default=None, help="Freshness window in hours (overrides config).")
    parser.add_argument(
        "--include-seen",
        action="store_true",
        help="Include previously seen items from earlier days in daily Markdown output.",
    )
    parser.add_argument("--date", type=str, default=None, help="Override run date (YYYY-MM-DD).")
    parser.add_argument("--sources-file", type=Path, default=None, help="Path to custom sources.yaml.")
    parser.add_argument("--skip-llm", action="store_true", help="Skip Tier 2 LLM briefing generation.")
    parser.add_argument("--quiet", action="store_true", help="Suppress stdout summary table.")
    return parser


def _print_summary(
    results: list[SourceRunResult],
    selected_count: int,
    new_count: int,
    latest_raw_path: Path,
    briefing_path: Path | None,
) -> None:
    print(f"AI Radar complete: {selected_count} items rendered ({new_count} newly stored)")
    print(f"Output: {latest_raw_path}")
    if briefing_path is not None:
        print(f"Briefing: {briefing_path}")
    print("-" * 88)
    print(f"{'Source':<30} {'Section':<14} {'Status':<8} {'Fetch':>6} {'Filt':>6} {'New':>6} {'ms':>7}")
    print("-" * 88)
    for res in results:
        name = (res.source_name[:28] + "..") if len(res.source_name) > 30 else res.source_name
        print(
            f"{name:<30} {res.section:<14} {res.status:<8} "
            f"{res.fetched_count:>6} {res.filtered_count:>6} {res.new_count:>6} {res.elapsed_ms:>7}"
        )
        if res.error:
            print(f"  -> {res.error}")
        if res.note:
            print(f"  -> {res.note}")
    print("-" * 88)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for ai-radar daily collection."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    config = load_config(sources_path=args.sources_file)
    window_hours = args.hours if args.hours is not None else config.window_hours
    now_utc = datetime.now(timezone.utc)
    cutoff = now_utc - timedelta(hours=window_hours)

    tz = _resolve_timezone(config.timezone_name)
    run_date = args.date or now_utc.astimezone(tz).strftime("%Y-%m-%d")

    results_by_index: dict[int, SourceRunResult] = {}
    items_by_index: dict[int, list[RadarItem]] = {}
    enabled_jobs: list[tuple[int, SourceConfig]] = []

    for idx, source in enumerate(config.sources):
        if not source.enabled:
            results_by_index[idx] = SourceRunResult(
                source_id=source.id,
                source_name=source.name,
                section=source.section,
                status="disabled",
            )
        else:
            enabled_jobs.append((idx, source))

    max_workers = max(1, min(config.max_workers, len(enabled_jobs) or 1))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {
            executor.submit(_run_single_source, source, config, now_utc, window_hours): idx
            for idx, source in enabled_jobs
        }
        for future in as_completed(future_map):
            idx = future_map[future]
            items, result = future.result()
            items_by_index[idx] = items
            results_by_index[idx] = result

    ordered_results = [results_by_index[i] for i in range(len(config.sources))]
    collected_items: list[RadarItem] = []
    for i in range(len(config.sources)):
        collected_items.extend(items_by_index.get(i, []))

    with RadarStorage(config.db_path) as storage:
        try:
            x_items, x_result = fetch_x_items(config, storage)
            if x_result.status != "disabled":
                x_items = [
                    it for it in x_items
                    if it.published_at is None or _ensure_utc(it.published_at) >= cutoff
                ]
                x_items, x_dropped = filter_and_rank_x_items(x_items, config.ai_keywords)
                x_result.filtered_count = len(x_items)
                if x_dropped:
                    x_result.note = f"已过滤 {x_dropped} 条闲聊 / 纯链接 / 低互动推文"
        except Exception as exc:
            x_items = []
            x_result = SourceRunResult(
                source_id="x_provider",
                source_name="X (Tier 2)",
                section="x",
                status="warn",
                error=f"{type(exc).__name__}: {exc}",
            )

        ordered_results.append(x_result)
        collected_items.extend(x_items)

        try:
            official_items, official_result = fetch_official_items(config, storage, now_utc)
        except Exception as exc:
            official_items = []
            official_result = SourceRunResult(
                source_id="x_official",
                source_name="X 官方号点名",
                section="official_picks",
                status="warn",
                error=f"{type(exc).__name__}: {exc}",
            )
        ordered_results.append(official_result)
        collected_items.extend(official_items)

        deduped_items = _deduplicate_items(collected_items)
        selected_items, new_total = storage.upsert_items(
            deduped_items,
            run_date=run_date,
            include_seen=args.include_seen,
        )

        # Carry over items fetched earlier but never delivered in a briefing
        # (e.g. cursor-based X items when a previous run's LLM step failed).
        backlog_since = (now_utc - timedelta(hours=_BACKLOG_HOURS)).isoformat()
        backlog = storage.get_unbriefed_items(
            backlog_since,
            exclude_keys={item.item_key for item in selected_items},
            run_date=run_date,
        )
        selected_items.extend(backlog)

        selected_counts: dict[str, int] = {}
        for item in selected_items:
            selected_counts[item.source_id] = selected_counts.get(item.source_id, 0) + 1

        for res in ordered_results:
            if res.source_id == "x_provider":
                res.new_count = sum(1 for item in selected_items if item.section == "x")
                if res.filtered_count == 0:
                    res.filtered_count = res.new_count
            else:
                # Items rendered in this issue (new today or carried over), not just DB inserts.
                res.new_count = selected_counts.get(res.source_id, 0)

        markdown_text = render_daily_markdown(
            selected_items,
            ordered_results,
            run_date=run_date,
            window_hours=window_hours,
            generated_at=now_utc,
        )
        dated_path, latest_raw_path, report_path = write_daily_outputs(
            config.daily_dir,
            run_date,
            markdown_text,
            ordered_results,
            items=selected_items,
        )

        briefing_path: Path | None = None
        llm_enabled = (config.llm_provider or "none").strip().lower() not in ("", "none", "off", "false")
        if llm_enabled and not args.skip_llm:
            try:
                briefing_path = maybe_generate_briefing(config, latest_raw_path, run_date)
            except Exception as exc:
                print(f"[warn] Tier 2 LLM briefing skipped due to error: {exc}", file=sys.stderr)

        # Only mark items as delivered once they actually reached a reader:
        # a generated briefing (Tier 2), or the raw Markdown when no LLM is configured (Tier 1).
        # A failed or skipped LLM run leaves them pending for the next run.
        delivered = briefing_path is not None or not llm_enabled
        briefed_count = (
            storage.mark_briefed([item.item_key for item in selected_items], run_date)
            if delivered
            else 0
        )

        run_summary = {
            "run_date": run_date,
            "window_hours": window_hours,
            "generated_at": now_utc.isoformat(),
            "fetched_total": sum(r.fetched_count for r in ordered_results),
            "filtered_total": sum(r.filtered_count for r in ordered_results),
            "deduped_total": len(deduped_items),
            "rendered_total": len(selected_items),
            "new_total": new_total,
            "dated_raw_path": str(dated_path),
            "latest_raw_path": str(latest_raw_path),
            "report_path": str(report_path),
            "briefing_path": str(briefing_path) if briefing_path else "",
            "backlog_carried": len(backlog),
            "marked_briefed": briefed_count,
        }
        storage.record_run(run_date, json.dumps(run_summary, ensure_ascii=False))

    if not args.quiet:
        _print_summary(ordered_results, len(selected_items), new_total, latest_raw_path, briefing_path)

    has_required_ok = any(
        r.status == "ok" for r in ordered_results if r.source_id not in _OPTIONAL_PROVIDERS
    )
    has_required_error = any(
        r.status == "error" for r in ordered_results if r.source_id not in _OPTIONAL_PROVIDERS
    )
    if has_required_error and not has_required_ok and not selected_items:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Month backfill: collect a whole month from every source, split it into daily issues,
generate each day's briefing, and build a month overview page.

Kept apart from the daily pipeline: its own database and folder (default state/backfill/YYYY-MM),
so production cursors and "already delivered" marks are untouched.

    python -m ai_radar.backfill --month 2026-11 --x-budget 2.0

X spend is capped by --x-budget (twitterapi.io ≈ $0.15 / 1,000 tweets).
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any
import urllib.error
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from ai_radar.config import AppConfig, load_config, matches_ai_keywords
from ai_radar.fetchers import fetch_source, hackernews
from ai_radar.http_client import fetch_json, post_json
from ai_radar.models import RadarItem, SourceConfig, SourceRunResult, parse_datetime
from ai_radar.providers.llm_provider import _extract_completion_text, maybe_generate_briefing
from ai_radar.providers.x_official import XBudget, fetch_official_items
from ai_radar.providers.x_provider import _extract_tweet_list, _tweet_to_item, filter_and_rank_x_items
from ai_radar.radar_schema import RadarDoc, load_taxonomy
from ai_radar.renderer import _atomic_write_text, render_daily_markdown, write_daily_outputs
from ai_radar.repo_safety import enrich_and_filter_github_items
from ai_radar.storage import RadarStorage

_CST = ZoneInfo("Asia/Shanghai")
# Sources whose live feed only shows "now" and has no history; replaced by range queries below.
_SKIP_LIVE = {"github_trending", "github_emerging_skills", "hacker_news_front", "hacker_news_show",
              "hf_trending_spaces", "bilibili_follow"}
# Undated feeds: put their items on the last day of the month.
_UNDATED_TO_LAST_DAY = {"taptap_maker_showcase", "google_developers_blog"}


_TWITTERAPI_IO_LIST_URL = "https://api.twitterapi.io/twitter/list/tweets"


def _ensure_utc(dt: datetime | None) -> datetime:
    if dt is None:
        return datetime.min.replace(tzinfo=timezone.utc)
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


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


def _log(msg: str) -> None:
    print(f"[backfill] {msg}", file=sys.stderr, flush=True)


def _result(sid: str, name: str, section: str, items: list[RadarItem], started: float,
            error: str = "", note: str = "") -> SourceRunResult:
    return SourceRunResult(source_id=sid, source_name=name, section=section,
                           status="warn" if error and not items else "ok",
                           fetched_count=len(items), filtered_count=len(items),
                           elapsed_ms=int((time.monotonic() - started) * 1000), error=error, note=note)


# ---------------------------------------------------------------- range fetchers

def _hn_range(config: AppConfig, start: datetime, end: datetime) -> tuple[list[RadarItem], list[SourceRunResult]]:
    items: list[RadarItem] = []
    results = []
    s, e = int(start.timestamp()), int(end.timestamp())
    for sid, name, group, tags, min_pts in (
        ("hn_month_top", "Hacker News（月度回溯）", "Hacker News 热议", "story", 100),
        ("hn_month_show", "Show HN（月度回溯）", "Show HN 新项目", "show_hn", 40),
    ):
        started = time.monotonic()
        got: list[RadarItem] = []
        try:
            for page in range(3):
                url = ("https://hn.algolia.com/api/v1/search?" + urlencode({
                    "tags": tags, "numericFilters": f"created_at_i>{s},created_at_i<{e},points>={min_pts}",
                    "hitsPerPage": 200, "page": page}))
                src = SourceConfig(id=sid, name=name, type="hackernews", url=url, section="community",
                                   group=group, ai_filter=True, min_points=min_pts, max_items=500)
                page_items = hackernews.fetch(src, config)
                got.extend(page_items)
                if len(page_items) < 5:
                    break
            results.append(_result(sid, name, "community", got, started))
        except Exception as exc:
            results.append(_result(sid, name, "community", got, started, error=f"{type(exc).__name__}: {exc}"))
        items.extend(got)
    return items, results


def _github_range(config: AppConfig, start: datetime, end: datetime) -> tuple[list[RadarItem], SourceRunResult]:
    """GitHub search allows at most 5 OR operators per query, so the topics are split."""
    started = time.monotonic()
    span = f"created:{start:%Y-%m-%d}..{(end - timedelta(days=1)):%Y-%m-%d} stars:>=100"
    topic_sets = (  # no parentheses: GitHub returns 0 for "(a OR b) qualifier"
        'mcp OR "claude code" OR "agent skill" OR "coding agent"',
        'antigravity OR "ai agent" OR codex OR "gemini cli"',
        '"ai game" OR "text-to-3d" OR "ai video" OR "game engine" OR blender',
    )
    merged: dict[str, RadarItem] = {}
    errors = []
    for i, topics in enumerate(topic_sets):
        src = SourceConfig(id="github_month", name="GitHub 新项目（月度回溯）", type="github_search",
                           url="https://api.github.com/search/repositories", section="community",
                           group="GitHub 新兴 Agent / MCP 工具", max_items=30,
                           extra={"query": f"{topics} {span}", "min_stars": 100})
        try:
            if i:
                time.sleep(2)
            for it in fetch_source(src, config):
                merged.setdefault(it.url, it)
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {exc}")
    items, dropped = enrich_and_filter_github_items(list(merged.values()), timeout=config.http_timeout)
    items.sort(key=lambda it: -int(it.extra.get("stars") or 0))
    return items[:40], _result("github_month", "GitHub 新项目（月度回溯）", "community", items[:40], started,
                               error=" / ".join(errors), note=("已过滤可疑仓库: " + "; ".join(dropped)) if dropped else "")


def _hf_range(config: AppConfig, start: datetime, end: datetime) -> tuple[list[RadarItem], SourceRunResult]:
    started = time.monotonic()
    src = next((s for s in config.sources if s.id == "hf_trending_spaces"), None)
    if src is None:
        return [], _result("hf_month", "HF Spaces", "showcase", [], started, error="source not configured")
    try:
        data = fetch_json("https://huggingface.co/api/spaces?" + urlencode(
            {"sort": "trendingScore", "direction": "-1", "limit": 1000, "full": "true"}), timeout=90)
        items = []
        for sp in data if isinstance(data, list) else []:
            created = parse_datetime(sp.get("createdAt"))
            if not created or not (start <= created < end) or int(sp.get("likes") or 0) < 20:
                continue
            card = sp.get("cardData") or {}
            sid = str(sp.get("id") or "")
            items.append(RadarItem(
                item_key=f"hf:{sid}", canonical_url=f"https://huggingface.co/spaces/{sid}".lower(),
                source_id=src.id, source_name=src.name, section=src.section, group=src.group,
                title=f"{card.get('title') or sid.split('/')[-1]} ({sid})",
                url=f"https://huggingface.co/spaces/{sid}", published_at=created,
                summary=str(card.get("short_description") or ""), author=sid.split("/")[0],
                extra={"likes": int(sp.get("likes") or 0)}))
        items.sort(key=lambda i: -i.extra.get("likes", 0))
        return items[:60], _result("hf_month", "HF Spaces（本月新建）", "showcase", items[:60], started)
    except Exception as exc:
        return [], _result("hf_month", "HF Spaces", "showcase", [], started, error=f"{type(exc).__name__}: {exc}")


def _live_sources(config: AppConfig, start: datetime, end: datetime) -> tuple[list[RadarItem], list[SourceRunResult]]:
    """Feeds that already carry history (RSS, YouTube, changelogs, TapTap, Product Hunt, B站 contest)."""
    targets = [s for s in config.sources if s.enabled and s.id not in _SKIP_LIVE]
    items: list[RadarItem] = []
    results: list[SourceRunResult] = []

    def run(src: SourceConfig) -> tuple[list[RadarItem], SourceRunResult]:
        started = time.monotonic()
        try:
            raw = fetch_source(replace(src, max_items=200), config)
        except Exception as exc:
            return [], _result(src.id, src.name, src.section, [], started, error=f"{type(exc).__name__}: {exc}")
        kept = []
        for it in raw:
            if src.ai_filter and not matches_ai_keywords(f"{it.title}\n{it.summary}", config.ai_keywords):
                continue
            if it.published_at is None:
                if src.id in _UNDATED_TO_LAST_DAY:
                    it.published_at = end - timedelta(hours=1)
                    kept.append(it)
                continue
            if start <= it.published_at < end:
                kept.append(it)
        return kept, _result(src.id, src.name, src.section, kept, started)

    with ThreadPoolExecutor(max_workers=6) as pool:
        for fut in as_completed([pool.submit(run, s) for s in targets]):
            got, res = fut.result()
            items.extend(got)
            results.append(res)
    return items, results


# ---------------------------------------------------------------- month overview

_MONTH_PROMPT = """你是读者的私人 AI 情报编辑。下面是 {month} 整月每日早报里的全部条目（每行：编号｜日期｜类型｜标题｜摘要）。
请只根据这些条目，输出一个 JSON 对象，不要其他文字：
{{
  "overview": "不超过 60 字，这个月最重要的两三个变化",
  "summaries": {{"works": ["本月作品墙要点 3–5 条，点名具体作品和工具"], "tips": ["本月技巧与信息差要点 3–5 条"], "agents": ["各 Agent 工具本月变化 3–5 条"]}},
  "routes": ["本月反复出现的技术路线 3–6 条，写成 A → B → C"],
  "top": [最值得回看的 10 个条目编号]
}}
只用条目里出现过的信息，不要编造。"""


def _month_summary(config: AppConfig, month: str, entries: list[Any]) -> dict[str, Any]:
    lines = [f"{i}｜{e.day}｜{e.kind}｜{e.title}｜{e.summary[:80]}" for i, e in enumerate(entries)]
    base = (config.llm_base_url or "https://api.openai.com/v1").rstrip("/")
    endpoint = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
    payload: dict[str, Any] = {
        "model": config.llm_model,
        "messages": [{"role": "system", "content": _MONTH_PROMPT.format(month=month)},
                     {"role": "user", "content": "\n".join(lines)[:60000]}],
        "temperature": 0.3, "max_tokens": 4000, "response_format": {"type": "json_object"},
    }
    if "dashscope" in base.lower():
        payload["enable_thinking"] = False
    resp = post_json(endpoint, payload, headers={"Authorization": f"Bearer {config.llm_api_key}",
                                                 "Content-Type": "application/json"}, timeout=300)
    text = _extract_completion_text(resp)
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


def _raw_total(out_dir: Path) -> int | None:
    try:
        return int(json.loads((out_dir / "collect-report.json").read_text(encoding="utf-8"))["items"])
    except (OSError, KeyError, ValueError):
        return None


def build_month_overview(config: AppConfig, out_dir: Path, month: str, *, use_llm: bool = True) -> Path:
    from ai_radar.html_radar import render_radar_page
    from ai_radar.html_renderer import _load_media_for_date

    daily = out_dir / "daily"
    month_doc = RadarDoc(date=f"{month}-01", window_text=f"{month} 整月")
    media: dict[str, str] = {}
    seen: set[str] = set()
    days = []
    for path in sorted(daily.glob(f"{month}-??-radar.json")):
        day = path.name[:10]
        doc = RadarDoc.from_dict(json.loads(path.read_text(encoding="utf-8")))
        days.append((day, doc.overview, len(doc.entries)))
        media.update(_load_media_for_date(daily, day))
        for e in doc.entries:
            key = e.links[0].url if e.links else e.title
            if key in seen:
                continue
            seen.add(key)
            e.day, e.top = day, False
            month_doc.entries.append(e)
        month_doc.agent_cards.extend(doc.agent_cards)

    # One card per agent: keep the latest day's card.
    latest: dict[str, Any] = {}
    for c in month_doc.agent_cards:
        latest[c.agent] = c
    month_doc.agent_cards = list(latest.values())[:8]

    previous = out_dir / "month-radar.json"
    if not use_llm and previous.exists():
        # Rebuild the page without another model call: reuse the last summary.
        old = RadarDoc.from_dict(json.loads(previous.read_text(encoding="utf-8")))
        month_doc.overview, month_doc.summaries, month_doc.routes = old.overview, old.summaries, old.routes
        old_top = {e.links[0].url for e in old.entries if e.top and e.links}
        for e in month_doc.entries:
            e.top = bool(e.links) and e.links[0].url in old_top
    if use_llm and month_doc.entries:
        try:
            summ = _month_summary(config, month, month_doc.entries)
            month_doc.overview = str(summ.get("overview") or "")
            month_doc.summaries = {k: [str(x) for x in v][:5] for k, v in (summ.get("summaries") or {}).items()}
            month_doc.routes = [str(r) for r in summ.get("routes") or []][:6]
            for idx in summ.get("top") or []:
                if isinstance(idx, int) and 0 <= idx < len(month_doc.entries):
                    month_doc.entries[idx].top = True
        except Exception as exc:
            _log(f"month summary skipped: {exc}")
    if not month_doc.overview:
        month_doc.overview = f"{month} 共 {len(days)} 期、{len(month_doc.entries)} 条精选。"
    month_doc.check_summary = "每期已单独核对出处"

    (out_dir / "month-radar.json").write_text(json.dumps(month_doc.to_dict(), ensure_ascii=False, indent=1))
    page = render_radar_page(
        month_doc,
        taxonomy=load_taxonomy(config.project_root / "config" / "profile.yaml"),
        media=media,
        archive_href="daily/index.html",
        month_days=[(d, ov, n, f"daily/{d}-briefing.html") for d, ov, n in days],
        date_label=f"{int(month[5:])} 月",
        kicker=f"{month[:4]} · 月度回溯 · {len(days)} 期",
        top_limit=10,
        page_title=f"AI Radar {int(month[5:])} 月回溯",
        raw_count=_raw_total(out_dir),
    )
    target = out_dir / "index.html"
    _atomic_write_text(target, page)
    return target


# ---------------------------------------------------------------- main

def run_backfill(month: str, out_dir: Path, x_budget: float, use_llm: bool, workers: int, only_days: set[str]) -> int:
    config = load_config()
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = replace(config, data_dir=out_dir, db_path=out_dir / "ai_radar.db", daily_dir=out_dir / "daily")
    y, m = int(month[:4]), int(month[5:7])
    start = datetime(y, m, 1, tzinfo=_CST).astimezone(timezone.utc)
    end = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=_CST).astimezone(timezone.utc)
    budget = XBudget(x_budget)

    _log("collecting free sources …")
    items, results = _live_sources(cfg, start, end)
    for fn in (_hn_range,):
        got, res = fn(cfg, start, end)
        items += got
        results += res
    for fn in (_github_range, _hf_range):
        got, res = fn(cfg, start, end)
        items += got
        results.append(res)

    with RadarStorage(cfg.db_path) as storage:
        if cfg.x_api_key:
            _log(f"collecting official accounts (budget ${x_budget:.2f}) …")
            off_items, off_res = fetch_official_items(
                cfg, storage, now_utc=end, since_utc=start, until_utc=end, max_pages=15,
                budget=XBudget(x_budget * 0.6), use_cursor_state=False, max_tco_resolves=800)
            budget.spent += off_res.fetched_count * XBudget.PER_TWEET
            items += off_items
            results.append(off_res)
            if cfg.x_list_id and not budget.exhausted:
                pages = max(1, int((x_budget - budget.spent) / (20 * XBudget.PER_TWEET)))
                _log(f"collecting X list (≤ {pages} pages) …")
                x_items, x_res = _fetch_x_monthly(replace(cfg, x_provider="twitterapi_io"), since_utc=start, max_pages=pages)
                budget.charge(x_res.fetched_count)
                x_items = [i for i in x_items if i.published_at and start <= i.published_at < end]
                x_items, dropped = filter_and_rank_x_items(x_items, cfg.ai_keywords, max_items=0)
                x_res.filtered_count, x_res.note = len(x_items), f"已过滤 {dropped} 条闲聊"
                items += x_items
                results.append(x_res)
        _log(f"X spend ≈ ${budget.spent:.2f}; {len(items)} items collected")

        by_day: dict[str, list[RadarItem]] = {}
        for it in items:
            if it.published_at is None:
                continue
            by_day.setdefault(it.published_at.astimezone(_CST).strftime("%Y-%m-%d"), []).append(it)

        day_list = sorted(d for d in by_day if d.startswith(month) and (not only_days or d in only_days))
        raw_paths: dict[str, Path] = {}
        for day in day_list:
            day_items, _ = storage.upsert_items(by_day[day], run_date=day, include_seen=True)
            day_results = [replace(r, fetched_count=sum(1 for i in day_items if i.source_id == r.source_id),
                                   filtered_count=sum(1 for i in day_items if i.source_id == r.source_id))
                           for r in results]
            md = render_daily_markdown(day_items, day_results, run_date=day, window_hours=24,
                                       generated_at=datetime.now(timezone.utc))
            dated, _, _ = write_daily_outputs(cfg.daily_dir, day, md, day_results, items=day_items)
            raw_paths[day] = dated
        _atomic_write_text(out_dir / "collect-report.json", json.dumps({
            "month": month, "x_spend_usd": round(budget.spent, 3), "items": len(items),
            "days": {d: len(by_day[d]) for d in day_list},
            "sources": [{"id": r.source_id, "status": r.status, "count": r.filtered_count, "error": r.error,
                         "note": r.note} for r in results]}, ensure_ascii=False, indent=1))

    if use_llm:
        _log(f"generating {len(raw_paths)} daily briefings with {workers} workers …")

        def gen(day: str) -> str:
            for attempt in range(2):
                try:
                    maybe_generate_briefing(cfg, raw_paths[day], day)
                    return f"{day} ok"
                except Exception as exc:
                    if attempt:
                        return f"{day} failed: {exc}"
                    time.sleep(5)
            return f"{day} failed"

        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            for fut in as_completed([pool.submit(gen, d) for d in raw_paths]):
                _log(fut.result())

    page = build_month_overview(cfg, out_dir, month, use_llm=use_llm)
    _log(f"done: {page}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ai-radar-backfill", description=__doc__)
    ap.add_argument("--month", required=True, help="YYYY-MM")
    ap.add_argument("--out", type=Path, default=None, help="output folder (default state/backfill/YYYY-MM)")
    ap.add_argument("--x-budget", type=float, default=2.0, help="max X API spend in USD")
    ap.add_argument("--skip-llm", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--days", default="", help="comma-separated YYYY-MM-DD subset (for testing)")
    ap.add_argument("--overview-only", action="store_true", help="only rebuild the month overview page")
    ap.add_argument("--regen", action="store_true",
                    help="re-generate every day's briefing from the saved raw files (no collection, no X cost)")
    a = ap.parse_args(argv)
    out = a.out or (Path(__file__).resolve().parents[2] / "state" / "backfill" / a.month)
    if a.overview_only:
        cfg = load_config()
        cfg = replace(cfg, data_dir=out, db_path=out / "ai_radar.db", daily_dir=out / "daily")
        print(build_month_overview(cfg, out, a.month, use_llm=not a.skip_llm))
        return 0
    only = {d.strip() for d in a.days.split(",") if d.strip()}
    if a.regen:
        return regen_month(a.month, out, a.workers, only)
    return run_backfill(a.month, out, a.x_budget, not a.skip_llm, a.workers, only)


def regen_month(month: str, out_dir: Path, workers: int, only_days: set[str]) -> int:
    """Re-run the model over saved raw files (e.g. after a prompt change), then rebuild the overview."""
    cfg = load_config()
    cfg = replace(cfg, data_dir=out_dir, db_path=out_dir / "ai_radar.db", daily_dir=out_dir / "daily")
    raws = {p.name[:10]: p for p in sorted(cfg.daily_dir.glob(f"{month}-??-raw.md"))
            if not only_days or p.name[:10] in only_days}
    _log(f"regenerating {len(raws)} briefings …")

    def gen(day: str) -> str:
        for attempt in range(2):
            try:
                maybe_generate_briefing(cfg, raws[day], day)
                return f"{day} ok"
            except Exception as exc:
                if attempt:
                    return f"{day} failed: {exc}"
                time.sleep(5)
        return f"{day} failed"

    failed = 0
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for fut in as_completed([pool.submit(gen, d) for d in raws]):
            msg = fut.result()
            failed += "failed" in msg
            _log(msg)
    build_month_overview(cfg, out_dir, month, use_llm=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

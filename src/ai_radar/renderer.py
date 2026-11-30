from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ai_radar.models import RadarItem, SourceRunResult

_SECTION_ORDER: tuple[tuple[str, str], ...] = (
    ("tools", "1. 核心工具更新与 Changelog"),
    ("youtube", "2. YouTube 精选视频"),
    ("community", "3. 开源与技术社区"),
)
_OPTIONAL_SECTIONS: tuple[tuple[str, str], ...] = (
    ("big5", "五大厂官方动态"),
    ("tips_and_news", "主流 AI 资讯与实用技巧"),
    ("x", "X 动态 (Tier 2)"),
)


def _ensure_utc(dt: datetime | None) -> datetime:
    if dt is None:
        return datetime.min.replace(tzinfo=timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _format_duration(seconds: Any) -> str:
    try:
        total = int(seconds)
    except (TypeError, ValueError):
        return ""
    if total <= 0:
        return ""
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}h{minutes:02d}m{secs:02d}s"
    if minutes:
        return f"{minutes}m{secs:02d}s"
    return f"{secs}s"


def _escape_table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip()


def _format_item_lines(item: RadarItem) -> list[str]:
    title_safe = item.title.replace("[", "\\[").replace("]", "\\]")
    lines = [f"- **[{title_safe}]({item.url})**"]

    meta_parts: list[str] = []
    if item.source_name and item.source_name != item.group:
        meta_parts.append(item.source_name)
    if item.published_at is not None:
        meta_parts.append(_ensure_utc(item.published_at).strftime("%Y-%m-%d %H:%M UTC"))
    if item.author and item.author not in {item.source_name, item.group}:
        meta_parts.append(f"by {item.author}")

    extra = item.extra or {}
    if "duration_seconds" in extra:
        dur = _format_duration(extra["duration_seconds"])
        if dur:
            meta_parts.append(f"时长 {dur}")
    if "views" in extra:
        try:
            meta_parts.append(f"{int(extra['views']):,} views")
        except (TypeError, ValueError):
            meta_parts.append(f"{extra['views']} views")
    if "points" in extra:
        pts = extra.get("points", 0)
        comments = extra.get("num_comments", 0)
        meta_parts.append(f"{pts} pts / {comments} comments")
    if "stars" in extra:
        try:
            star_str = f"★ {int(extra['stars']):,}"
        except (TypeError, ValueError):
            star_str = f"★ {extra['stars']}"
        lang = str(extra.get("language") or "").strip()
        meta_parts.append(f"{star_str} · {lang}" if lang else star_str)
    if any(k in extra for k in ("likes", "retweets", "bookmarks")):
        eng_parts: list[str] = []
        if extra.get("likes") is not None:
            eng_parts.append(f"{int(extra['likes']):,} likes")
        if extra.get("retweets") is not None:
            eng_parts.append(f"{int(extra['retweets']):,} RTs")
        if extra.get("bookmarks") is not None:
            eng_parts.append(f"{int(extra['bookmarks']):,} bookmarks")
        if eng_parts:
            meta_parts.append(" / ".join(eng_parts))
    if extra.get("hn_url") and extra.get("hn_url") != item.url:
        meta_parts.append(f"[HN 讨论]({extra['hn_url']})")

    tags_lower = {t.lower() for t in item.tags}
    if "short" in tags_lower:
        meta_parts.append("`Short`")
    visible_tags = [t for t in item.tags if t.lower() != "short"][:4]
    if visible_tags:
        meta_parts.append(" ".join(f"`#{t}`" for t in visible_tags))

    if meta_parts:
        lines.append(f"  - {' · '.join(meta_parts)}")
    if item.summary:
        lines.append(f"  - {item.summary}")
    return lines


def _render_section(section_title: str, section_items: list[RadarItem]) -> list[str]:
    lines = [f"## {section_title}", ""]
    if not section_items:
        lines.append("_暂无符合时间窗口的新内容。_")
        lines.append("")
        return lines

    grouped: dict[str, list[RadarItem]] = {}
    for item in section_items:
        group_name = item.group or item.source_name or "Other"
        grouped.setdefault(group_name, []).append(item)

    for group_name, group_items in grouped.items():
        lines.append(f"### {group_name}")
        lines.append("")
        sorted_items = sorted(
            group_items,
            key=lambda it: (_ensure_utc(it.published_at), it.title.lower()),
            reverse=True,
        )
        for item in sorted_items:
            lines.extend(_format_item_lines(item))
        lines.append("")

    return lines


def render_daily_markdown(
    items: list[RadarItem],
    results: list[SourceRunResult],
    run_date: str,
    window_hours: int,
    generated_at: datetime,
) -> str:
    """Render deduplicated radar items and per-source run results to Markdown."""
    gen_utc = _ensure_utc(generated_at).strftime("%Y-%m-%d %H:%M:%S UTC")

    by_section: dict[str, list[RadarItem]] = {}
    for item in items:
        by_section.setdefault(item.section, []).append(item)

    lines: list[str] = [
        f"# AI Radar 每日原始情报 ({run_date})",
        "",
        f"- 生成时间: `{gen_utc}`",
        f"- 时间窗口: 最近 `{window_hours}` 小时",
        f"- 收录条目: `{len(items)}` 条",
        "",
    ]

    for section_key, section_title in _SECTION_ORDER:
        lines.extend(_render_section(section_title, by_section.get(section_key, [])))

    for section_key, section_title in _OPTIONAL_SECTIONS:
        sec_items = by_section.get(section_key, [])
        if sec_items:
            lines.extend(_render_section(section_title, sec_items))

    lines.extend(
        [
            "## 抓取状态汇总",
            "",
            "| 来源 | 分区 | 状态 | 抓取 | 过滤后 | 新增 | 耗时(ms) | 备注 |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
        ]
    )

    for res in results:
        note = _escape_table_cell(res.error) if res.error else "-"
        lines.append(
            f"| {_escape_table_cell(res.source_name)} | {_escape_table_cell(res.section)} | "
            f"{res.status} | {res.fetched_count} | {res.filtered_count} | {res.new_count} | "
            f"{res.elapsed_ms} | {note} |"
        )
    lines.append("")

    return "\n".join(lines)


def _atomic_write_text(target_path: Path, content: str) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(target_path.parent),
            prefix=f".{target_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_file.write(content)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
            tmp_path = tmp_file.name
        os.replace(tmp_path, target_path)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def write_daily_outputs(
    daily_dir: Path,
    run_date: str,
    markdown_text: str,
    results: list[SourceRunResult],
) -> tuple[Path, Path, Path]:
    """Write dated raw Markdown, atomically update latest-raw.md, and write latest-report.json."""
    daily_dir.mkdir(parents=True, exist_ok=True)

    dated_path = daily_dir / f"{run_date}-raw.md"
    dated_path.write_text(markdown_text, encoding="utf-8")

    latest_path = daily_dir / "latest-raw.md"
    _atomic_write_text(latest_path, markdown_text)

    report_payload = {
        "run_date": run_date,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "totals": {
            "sources": len(results),
            "ok": sum(1 for r in results if r.status == "ok"),
            "warn": sum(1 for r in results if r.status == "warn"),
            "error": sum(1 for r in results if r.status == "error"),
            "disabled": sum(1 for r in results if r.status == "disabled"),
            "fetched_count": sum(r.fetched_count for r in results),
            "filtered_count": sum(r.filtered_count for r in results),
            "new_count": sum(r.new_count for r in results),
        },
        "results": [asdict(r) for r in results],
    }
    report_path = daily_dir / "latest-report.json"
    _atomic_write_text(
        report_path,
        json.dumps(report_payload, ensure_ascii=False, indent=2) + "\n",
    )

    return dated_path, latest_path, report_path

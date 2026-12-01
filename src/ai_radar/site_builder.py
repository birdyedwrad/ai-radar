"""GitHub Pages site: one day per page, organised by month, plus a research hub.

Day sources are merged: the live daily folder (state/daily) and month backfills
(state/backfill/YYYY-MM/daily). For a date present in both, the structured (radar JSON)
version wins, live daily first.

Site layout (all pages at the site root, so links stay simple):
  index.html / latest-briefing.html   latest day
  YYYY-MM-DD-briefing.html            one page per day (menu + previous / next day)
  YYYY-MM-DD-raw.html                 that day's raw material (research hub)
  month-YYYY-MM.html                  month overview (from a backfill)
  research.html                       research hub: month overviews + every day's raw material
  archive.html                        all days grouped by month
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date as Date, timedelta
import html
import json
from pathlib import Path
import re
import shutil
from typing import Any

from ai_radar.radar_schema import RadarDoc, load_glossary, load_taxonomy

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def _esc(text: Any) -> str:
    return html.escape(str(text or ""))


@dataclass
class Day:
    date: str
    folder: Path
    radar: RadarDoc | None
    md: Path | None

    @property
    def overview(self) -> str:
        if self.radar:
            return self.radar.overview
        return ""

    @property
    def count(self) -> int:
        return len(self.radar.entries) if self.radar else 0


def _load_radar(path: Path) -> RadarDoc | None:
    from ai_radar.radar_schema import _level_of

    try:
        doc = RadarDoc.from_dict(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError):
        return None
    for e in doc.entries:  # older files / back-filled works may lack a level
        if not e.level:
            e.level = _level_of(e)
    return doc


def collect_days(state_dir: Path) -> dict[str, Day]:
    days: dict[str, Day] = {}
    live = state_dir / "daily"
    backfills = sorted((state_dir / "backfill").glob("????-??/daily")) if (state_dir / "backfill").is_dir() else []

    for folder in [live, *backfills]:
        if not folder.is_dir():
            continue
        for rj in sorted(folder.glob("????-??-??-radar.json")):
            d = rj.name[:10]
            if d in days and days[d].radar is not None:
                continue  # live daily (scanned first) wins
            radar = _load_radar(rj)
            if radar is not None:
                days[d] = Day(d, folder, radar, folder / f"{d}-briefing.md")
    # Markdown-only days (older format) when nothing structured exists for that date.
    if live.is_dir():
        for md in sorted(live.glob("????-??-??-briefing.md")):
            d = md.name[:10]
            if d not in days:
                days[d] = Day(d, live, None, md)
    return dict(sorted(days.items()))


# ---------------------------------------------------------------- menu

def build_menu(days: dict[str, Day], months_with_overview: set[str], current: str) -> str:
    by_month: dict[str, list[Day]] = {}
    for d in days.values():
        by_month.setdefault(d.date[:7], []).append(d)
    cur_month = current[:7] if _DATE_RE.match(current) or re.match(r"\d{4}-\d{2}$", current) else ""
    blocks = []
    for month in sorted(by_month, reverse=True):
        y, m = month.split("-")
        items = []
        if month in months_with_overview:
            on = " on" if current == month else ""
            items.append(f'<li><a class="month{on}" href="month-{month}.html">月度总览</a></li>')
        for d in sorted(by_month[month], key=lambda x: x.date, reverse=True):
            on = ' class="on"' if d.date == current else ""
            items.append(f'<li><a{on} href="{d.date}-briefing.html">{d.date[5:]}<span class="n">{d.count or ""}</span></a></li>')
        is_open = " open" if (month == cur_month or (not cur_month and not blocks)) else ""
        blocks.append(f'<details{is_open}><summary>{y} 年 {int(m)} 月</summary><ul>{"".join(items)}</ul></details>')
    return (
        '<input type="checkbox" id="menu-t" aria-hidden="true">'
        '<aside class="side" aria-label="按日期浏览">'
        '<label class="menu-close" for="menu-t">关闭 ×</label>'
        '<a class="home" href="index.html">AI RADAR · 最新一期</a>'
        + "".join(blocks)
        + '<div class="group"><ul>'
        + f'<li><a{" class=\"on\"" if current == "research" else ""} href="research.html">调研中心</a></li>'
        + f'<li><a{" class=\"on\"" if current == "archive" else ""} href="archive.html">全部往期</a></li>'
        + '</ul></div></aside>'
    )


# ---------------------------------------------------------------- simple pages

def _shell(title: str, menu: str, body: str, nav: str = "") -> str:
    from ai_radar.html_minimal import SCRIPT as RAW_SCRIPT
    from ai_radar.html_radar import CSS

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title>
<style>{CSS}</style>
</head>
<body class="has-menu">
{menu}
<header class="topbar"><div class="wrap"><label class="menu-btn" for="menu-t">目录</label><a class="brand" href="index.html">AI RADAR</a><nav aria-label="页面导航">{nav}</nav></div></header>
<main class="wrap">{body}</main>
<footer><div class="wrap">AI Radar · 和 aihot 互补的个人情报站 · 风格：极简主义</div></footer>
<script>{RAW_SCRIPT}</script>
</body>
</html>
"""


def _fresh_raw_items(day: Day) -> list[Any]:
    """Raw items for a day, dropping posts published more than 3 days before it."""
    from ai_radar.html_renderer import _load_raw_items_for_date

    items = _load_raw_items_for_date(day.folder, day.date)
    cutoff = (Date.fromisoformat(day.date) - timedelta(days=3)).isoformat()
    kept = []
    for it in items:
        m = _DATE_RE.search(it.meta or "")
        if m and m.group(1) < cutoff:
            continue
        kept.append(it)
    return kept


def render_raw_page(day: Day, raw_items: list[Any], menu: str) -> str:
    from ai_radar.html_minimal import _render_raw

    head = (
        f'<div class="head"><div class="pager"><a href="{day.date}-briefing.html">‹ 回到 {day.date[5:]} 早报</a>'
        f'<a href="research.html">调研中心 ›</a></div>'
        f'<p class="kicker">调研中心 · 原始素材</p><p class="date">{day.date[5:].replace("-", ".")}</p>'
        f'<p class="overview narrow">当天抓到的全部内容（已去掉发布超过 3 天的旧帖），早报从这里挑选。</p></div>'
    )
    return _shell(f"原始素材 · {day.date}", menu, head + _render_raw(raw_items, f"{day.date} 原始素材"))


def render_research_hub(days: dict[str, Day], months: dict[str, Path], raw_counts: dict[str, int], menu: str) -> str:
    month_rows = []
    for month in sorted(months, reverse=True):
        rep = months[month] / "collect-report.json"
        stat = ""
        try:
            data = json.loads(rep.read_text(encoding="utf-8"))
            stat = f'采集 {data.get("items", "?")} 条 · X 费用约 ${data.get("x_spend_usd", "?")}'
        except (OSError, ValueError):
            pass
        mdoc = _load_radar(months[month] / "month-radar.json")
        ov = mdoc.overview if mdoc else ""
        month_rows.append(
            f'<li class="row"><p class="row-title"><a href="month-{month}.html">{month} 月度总览</a></p>'
            f'<p class="lead">{_esc(ov)}</p><p class="rel">{_esc(stat)}</p></li>'
        )
    raw_blocks = []
    by_month: dict[str, list[str]] = {}
    for d in days:
        by_month.setdefault(d[:7], []).append(d)
    for month in sorted(by_month, reverse=True):
        links = "".join(
            f'<li><a href="{d}-raw.html">{d[5:]}</a> <span class="n">{raw_counts.get(d, 0)} 条</span></li>'
            for d in sorted(by_month[month], reverse=True)
        )
        raw_blocks.append(f'<p class="cat"><b>{month}</b></p><ul class="rawdays">{links}</ul>')
    body = (
        '<div class="head"><p class="kicker">调研中心</p><p class="date">调研</p>'
        '<p class="overview narrow">月度总览和每天的原始素材都放在这里，只增不删。首页只放每天精选。</p></div>'
        f'<section class="sec"><div class="sec-head"><span class="sec-no">01</span><h2>月度总览</h2></div>'
        f'<ol class="rows narrow">{"".join(month_rows) or "<li>还没有月度回溯。</li>"}</ol></section>'
        f'<section class="sec"><div class="sec-head"><span class="sec-no">02</span><h2>每日原始素材</h2></div>'
        f'{"".join(raw_blocks)}</section>'
        '<style>.rawdays{list-style:none;padding:0;margin:0 0 24px;display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:6px 16px}'
        '.rawdays a{border-bottom:1px solid var(--line)}.rawdays .n{color:var(--note);font-size:12px}</style>'
    )
    return _shell("AI Radar 调研中心", menu, body)


def render_archive(days: dict[str, Day], months: set[str], menu: str) -> str:
    blocks = []
    by_month: dict[str, list[Day]] = {}
    for d in days.values():
        by_month.setdefault(d.date[:7], []).append(d)
    for month in sorted(by_month, reverse=True):
        rows = "".join(
            f'<li class="row"><p class="tagline"><span class="idx">{d.date}</span> · {d.count} 条精选</p>'
            f'<p class="row-title"><a href="{d.date}-briefing.html">{_esc(d.overview or d.date)}</a></p></li>'
            for d in sorted(by_month[month], key=lambda x: x.date, reverse=True)
        )
        extra = f' · <a href="month-{month}.html">月度总览 ›</a>' if month in months else ""
        blocks.append(
            f'<section class="sec"><div class="sec-head"><h2>{month}</h2><span class="sec-count">{len(by_month[month])} 期{extra}</span></div>'
            f'<ol class="rows narrow">{rows}</ol></section>'
        )
    body = f'<div class="head"><p class="kicker">全部往期 · 共 {len(days)} 期</p><p class="date">往期</p></div>{"".join(blocks)}'
    return _shell("AI Radar 全部往期", menu, body)


# ---------------------------------------------------------------- publish

def publish_site(daily_dir: Path, publish_dir: Path) -> tuple[Path, Path]:
    from ai_radar.html_radar import render_radar_page
    from ai_radar.html_renderer import (
        _atomic_write_text,
        _load_media_for_date,
        parse_briefing_markdown,
        render_briefing_html,
    )

    state = daily_dir.resolve().parent
    out = publish_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(out / ".nojekyll", "")

    taxonomy = load_taxonomy(_PROJECT_ROOT / "config" / "profile.yaml")
    glossary = load_glossary(_PROJECT_ROOT / "config" / "glossary.yaml")
    days = collect_days(state)
    months = {
        p.name: p for p in sorted((state / "backfill").glob("????-??"))
        if (p / "month-radar.json").exists()
    } if (state / "backfill").is_dir() else {}
    order = list(days)
    raw_counts: dict[str, int] = {}

    for i, d in enumerate(order):
        day = days[d]
        menu = build_menu(days, set(months), d)
        raw_items = _fresh_raw_items(day)
        raw_counts[d] = len(raw_items)
        raw_md = day.folder / f"{d}-raw.md"
        if raw_md.exists():
            shutil.copy2(raw_md, out / raw_md.name)
        _atomic_write_text(out / f"{d}-raw.html", render_raw_page(day, raw_items, menu))
        prev_href = f"{order[i - 1]}-briefing.html" if i > 0 else None
        next_href = f"{order[i + 1]}-briefing.html" if i + 1 < len(order) else None
        if day.radar is not None:
            page = render_radar_page(
                day.radar,
                taxonomy=taxonomy,
                media=_load_media_for_date(day.folder, d),
                archive_href="archive.html",
                menu_html=menu,
                prev_href=prev_href,
                next_href=next_href,
                raw_page_href=f"{d}-raw.html",
                raw_count=len(raw_items),
                glossary=glossary,
            )
        else:
            doc = parse_briefing_markdown(day.md.read_text(encoding="utf-8"), fallback_date=d)
            page = render_briefing_html(doc, archive_href="archive.html", raw_href=f"{d}-raw.html")
        _atomic_write_text(out / f"{d}-briefing.html", page)
        if i == len(order) - 1:
            _atomic_write_text(out / "index.html", page)
            _atomic_write_text(out / "latest-briefing.html", page)

    for month, folder in months.items():
        mdoc = _load_radar(folder / "month-radar.json")
        if mdoc is None:
            continue
        media: dict[str, str] = {}
        for d in days:
            if d.startswith(month):
                media.update(_load_media_for_date(days[d].folder, d))
        month_days = [(d, days[d].overview, days[d].count, f"{d}-briefing.html")
                      for d in sorted(days) if d.startswith(month)]
        try:
            collected = json.loads((folder / "collect-report.json").read_text(encoding="utf-8")).get("items")
        except (OSError, ValueError):
            collected = None
        page = render_radar_page(
            mdoc,
            taxonomy=taxonomy,
            media=media,
            archive_href="archive.html",
            month_days=month_days,
            date_label=f"{int(month[5:])} 月",
            kicker=f"{month[:4]} · 月度总览 · {len(month_days)} 期",
            top_limit=10,
            page_title=f"AI Radar {int(month[5:])} 月总览",
            raw_count=collected,
            menu_html=build_menu(days, set(months), month),
            glossary=glossary,
        )
        _atomic_write_text(out / f"month-{month}.html", page)

    _atomic_write_text(out / "research.html", render_research_hub(days, months, raw_counts, build_menu(days, set(months), "research")))
    archive = out / "archive.html"
    _atomic_write_text(archive, render_archive(days, set(months), build_menu(days, set(months), "archive")))
    if not order:
        _atomic_write_text(out / "index.html", _shell("AI Radar", "", '<div class="head"><p class="date">还没有早报</p></div>'))
    latest_report = daily_dir / "latest-report.json"
    if latest_report.is_file():
        shutil.copy2(latest_report, out / "latest-report.json")
    return out / "index.html", archive

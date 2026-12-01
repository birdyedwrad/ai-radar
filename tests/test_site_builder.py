from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from ai_radar.html_radar import render_radar_page
from ai_radar.radar_schema import RadarDoc, RadarEntry, Link, _level_of, load_glossary
from ai_radar.site_builder import build_menu, collect_days, publish_site

PROFILE = Path(__file__).resolve().parents[1] / "config"


def _radar(date: str, title: str, level: str = "入门", kind: str = "work") -> dict:
    return RadarDoc(date=date, overview=f"{date} 总览", entries=[
        RadarEntry(kind=kind, title=title, plain="大白话说明 MCP 是什么", relevance="跟你有关", level=level,
                   uses=["游戏"], platform="X", links=[Link("作品", f"https://x.com/a/status/{date[-2:]}")])
    ]).to_dict()


class TestSiteBuilder(unittest.TestCase):
    def _state(self, tmp: str) -> Path:
        state = Path(tmp) / "state"
        live = state / "daily"
        bf = state / "backfill" / "2026-11" / "daily"
        live.mkdir(parents=True)
        bf.mkdir(parents=True)
        (bf / "2026-11-29-radar.json").write_text(json.dumps(_radar("2026-11-29", "回溯 29")))
        (bf / "2026-11-30-radar.json").write_text(json.dumps(_radar("2026-11-30", "回溯 30")))
        (live / "2026-11-30-radar.json").write_text(json.dumps(_radar("2026-11-30", "线上 30")))
        (live / "2026-12-01-radar.json").write_text(json.dumps(_radar("2026-12-01", "线上 01")))
        (bf / "2026-11-29-raw.md").write_text(
            "## 1. 开源与技术社区\n\n### GitHub\n\n"
            "- **[new](https://github.com/a/new)**\n  - GitHub · 2026-11-29 10:00 UTC\n"
            "- **[old](https://github.com/a/old)**\n  - GitHub · 2026-11-20 10:00 UTC\n")
        (state / "backfill" / "2026-11" / "month-radar.json").write_text(json.dumps(_radar("2026-11-01", "月度")))
        return state

    def test_live_daily_wins_and_days_are_ordered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            days = collect_days(self._state(tmp))
        self.assertEqual(list(days), ["2026-11-29", "2026-11-30", "2026-12-01"])
        self.assertEqual(days["2026-11-30"].radar.entries[0].title, "线上 30")

    def test_menu_groups_by_month_and_marks_current(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            days = collect_days(self._state(tmp))
        menu = build_menu(days, {"2026-11"}, "2026-11-30")
        self.assertIn("2026 年 12 月", menu)
        self.assertIn('href="month-2026-11.html"', menu)
        self.assertIn('class="on" href="2026-11-30-briefing.html"', menu)
        self.assertIn('href="research.html"', menu)

    def test_publish_writes_days_raw_pages_month_and_hub(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = self._state(tmp)
            out = Path(tmp) / "site"
            publish_site(state / "daily", out)
            names = {p.name for p in out.iterdir()}
            self.assertTrue({"index.html", "archive.html", "research.html", "month-2026-11.html",
                             "2026-11-29-briefing.html", "2026-11-29-raw.html", ".nojekyll"} <= names)
            day = (out / "2026-11-30-briefing.html").read_text()
            self.assertIn("‹ 前一天", day)
            self.assertIn('href="2026-11-29-briefing.html"', day)
            self.assertIn('class="gl"', day)  # glossary tooltip on MCP
            raw = (out / "2026-11-29-raw.html").read_text()
            self.assertIn("github.com/a/new", raw)
            self.assertNotIn("github.com/a/old", raw)  # older than 3 days dropped
            self.assertIn("线上 01", (out / "index.html").read_text())


class TestReadability(unittest.TestCase):
    def test_level_defaults(self) -> None:
        self.assertEqual(_level_of(RadarEntry(kind="update", title="Codex 0.174", platform="GitHub")), "开发者")
        self.assertEqual(_level_of(RadarEntry(kind="work", title="小游戏", platform="X")), "入门")
        self.assertEqual(_level_of(RadarEntry(kind="tip", title="新用法", platform="X", level="入门")), "入门")

    def test_developer_entries_folded_and_plain_first(self) -> None:
        doc = RadarDoc(date="2026-12-01", entries=[
            RadarEntry(kind="tip", title="好上手的技巧", plain="一句大白话", summary="技术原文", level="进阶",
                       platform="X", links=[Link("原文", "https://x.com/a/status/1")]),
            RadarEntry(kind="update", title="API 参数变化", plain="开发者才用得上", level="开发者",
                       platform="网站", links=[Link("原文", "https://example.com/c")]),
        ])
        page = render_radar_page(doc, taxonomy={"uses": []}, glossary=load_glossary(PROFILE / "glossary.yaml"))
        easy = page.index("好上手的技巧")
        dev_zone = page.index('class="devzone"')
        self.assertLess(easy, dev_zone)
        self.assertGreater(page.index("参数变化"), dev_zone)  # "API" is wrapped by the glossary
        self.assertLess(page.index("一句大白话"), page.index("技术原文"))  # plain first, original folded


if __name__ == "__main__":
    unittest.main()

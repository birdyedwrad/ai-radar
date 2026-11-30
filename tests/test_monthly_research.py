from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai_radar.config import AppConfig
from ai_radar.html_renderer import build_daily_html, publish_pages_site
from ai_radar.models import RadarItem
from ai_radar.monthly_research import (
    _fetch_x_monthly,
    _select_balanced_x_items,
    _tweet_engagement_score,
)
from ai_radar.storage import RadarStorage


def _make_config(tmp_dir: Path, **overrides) -> AppConfig:
    data_dir = tmp_dir / "data"
    cfg = AppConfig(
        project_root=tmp_dir,
        data_dir=data_dir,
        db_path=data_dir / "ai_radar.db",
        daily_dir=data_dir / "daily",
        sources_path=tmp_dir / "config" / "sources.yaml",
        prompt_path=tmp_dir / "prompts" / "daily-briefing.md",
    )
    for k, v in overrides.items():
        setattr(cfg, k, v)
    return cfg


class TestMonthlyResearchAndSameDayRetention(unittest.TestCase):
    def test_storage_get_items_for_date_preserves_same_day_x_items(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "radar.db"
            x_item = RadarItem(
                item_key="xk1",
                canonical_url="https://x.com/op7418/status/100",
                source_id="x_twitterapi_io",
                source_name="X (twitterapi_io)",
                section="x",
                group="@op7418",
                title="@op7418: Great skill",
                url="https://x.com/op7418/status/100",
                published_at=datetime(2026, 11, 30, 8, 0, tzinfo=timezone.utc),
                summary="Workflow summary",
                author="@op7418",
                tags=["x", "twitterapi_io"],
                extra={"likes": 120, "bookmarks": 45},
            )
            gh_item = RadarItem(
                item_key="gk1",
                canonical_url="https://github.com/acme/tool",
                source_id="github_trending",
                source_name="GitHub Trending",
                section="community",
                group="GitHub Trending",
                title="acme/tool",
                url="https://github.com/acme/tool",
                published_at=None,
            )
            with RadarStorage(db_path) as storage:
                storage.upsert_items([x_item, gh_item], run_date="2026-11-30")
                loaded_x = storage.get_items_for_date("2026-11-30", section="x")

        self.assertEqual(len(loaded_x), 1)
        self.assertEqual(loaded_x[0].title, "@op7418: Great skill")
        self.assertEqual(loaded_x[0].extra["likes"], 120)
        self.assertEqual(loaded_x[0].extra["bookmarks"], 45)

    def test_fetch_x_monthly_stops_when_page_older_than_since_utc(self) -> None:
        now_utc = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        since_utc = now_utc - timedelta(days=30)

        page1 = {
            "tweets": [
                {
                    "id": "101",
                    "text": "Recent high signal post",
                    "createdAt": "2026-11-20T10:00:00Z",
                    "author": {"userName": "karpathy"},
                    "likeCount": 500,
                    "retweetCount": 100,
                    "bookmarkCount": 200,
                }
            ],
            "has_next_page": True,
            "next_cursor": "c2",
        }
        page2 = {
            "tweets": [
                {
                    "id": "102",
                    "text": "Too old post (40 days ago)",
                    "createdAt": "2026-10-20T10:00:00Z",
                    "author": {"userName": "karpathy"},
                }
            ],
            "has_next_page": True,
            "next_cursor": "c3",
        }

        calls: list[str] = []

        def fake_fetch_json(url: str, headers=None, timeout=20):
            calls.append(url)
            if "cursor=c2" in url:
                return page2
            return page1

        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(
                Path(tmp),
                x_provider="twitterapi_io",
                x_api_key="test-key",
                x_list_id="2127357421056397822",
            )
            with patch("ai_radar.monthly_research.time.sleep"):
                with patch("ai_radar.monthly_research.fetch_json", side_effect=fake_fetch_json):
                    items, res = _fetch_x_monthly(cfg, since_utc=since_utc, max_pages=10)

        self.assertEqual(res.status, "ok")
        self.assertEqual(len(calls), 2)  # Stopped immediately on page 2 without fetching c3
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].extra["likes"], 500)
        self.assertEqual(items[0].extra["bookmarks"], 200)
        self.assertGreater(_tweet_engagement_score(items[0]), 1000)

    def test_select_balanced_x_items_caps_prolific_author(self) -> None:
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        items = [
            RadarItem(
                item_key=f"a-{i}",
                canonical_url=f"https://x.com/spammer/status/{i}",
                source_id="x_twitterapi_io",
                source_name="X",
                section="x",
                group="@spammer",
                title=f"Post {i}",
                url=f"https://x.com/spammer/status/{i}",
                published_at=now - timedelta(hours=i),
                extra={"likes": 10 + i},
            )
            for i in range(15)
        ] + [
            RadarItem(
                item_key="b-1",
                canonical_url="https://x.com/karpathy/status/99",
                source_id="x_twitterapi_io",
                source_name="X",
                section="x",
                group="@karpathy",
                title="Karpathy essay",
                url="https://x.com/karpathy/status/99",
                published_at=now - timedelta(days=3),
                extra={"likes": 900},
            )
        ]

        selected = _select_balanced_x_items(items, per_author=5, max_total=10)
        spammer_count = sum(1 for it in selected if it.group == "@spammer")
        self.assertEqual(spammer_count, 5)
        self.assertEqual(selected[0].group, "@karpathy")

    def test_publish_pages_site_includes_research_html_and_nav_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            daily_dir = root / "daily"
            monthly_dir = root / "monthly"
            site_dir = root / "site"
            daily_dir.mkdir(parents=True)
            monthly_dir.mkdir(parents=True)

            daily_md = daily_dir / "2026-11-30-briefing.md"
            daily_md.write_text(
                "**早报日期：2026-11-30｜覆盖时间窗：最近 48 小时｜今日总览：日常更新。**\n\n"
                "### 1. 核心工具更新 & X 社区实操\n- **[Codex] 更新**\n  - **发生了什么**：test\n",
                encoding="utf-8",
            )
            build_daily_html(daily_md, daily_dir=daily_dir)

            (monthly_dir / "2026-11-raw.md").write_text(
                "# AI Radar 每日原始情报 (2026-11-30)\n\n## X 动态 (Tier 2)\n\n### @op7418\n\n"
                "- **[@op7418: Monthly gem](https://x.com/op7418/status/1)**\n  - 100 likes\n",
                encoding="utf-8",
            )
            (monthly_dir / "2026-11-research.md").write_text(
                "**早报日期：2026-11-30｜覆盖时间窗：过去 30 天（2026-10-31 至 2026-11-30）｜今日总览：月度调研总结。**\n\n"
                "### 1. 过去 30 天核心趋势与 X 社区高光\n- **[@op7418] 月度精选**\n  - **关键发现**：测试。[原文](https://x.com/op7418/status/1)\n",
                encoding="utf-8",
            )

            index_path, archive_path = publish_pages_site(
                daily_dir=daily_dir,
                publish_dir=site_dir,
                monthly_dir=monthly_dir,
            )
            research_path = site_dir / "research.html"
            self.assertTrue(research_path.is_file())
            self.assertTrue((site_dir / "2026-11-research-raw.md").is_file())
            self.assertIn("research.html", index_path.read_text(encoding="utf-8"))
            self.assertIn("research.html", archive_path.read_text(encoding="utf-8"))
            r_html = research_path.read_text(encoding="utf-8")
            self.assertIn("30天深度", r_html)
            self.assertIn("2026-11-research-raw.md", r_html)
            self.assertIn("过去 30 天高信号全量素材速览", r_html)


if __name__ == "__main__":
    unittest.main()

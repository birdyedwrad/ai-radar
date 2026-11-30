from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai_radar.config import AppConfig, load_config, matches_ai_keywords
from ai_radar.fetchers import aihot, hackernews, rss
from ai_radar.http_client import AIHOT_USER_AGENT
from ai_radar.models import (
    RadarItem,
    SourceConfig,
    SourceRunResult,
    canonicalize_url,
    make_item_key,
    parse_datetime,
    strip_html,
)
from ai_radar.renderer import render_daily_markdown, write_daily_outputs
from ai_radar.storage import RadarStorage


def _make_config(tmp_dir: Path, keywords: list[str] | None = None) -> AppConfig:
    data_dir = tmp_dir / "data"
    return AppConfig(
        project_root=tmp_dir,
        data_dir=data_dir,
        db_path=data_dir / "ai_radar.db",
        daily_dir=data_dir / "daily",
        sources_path=tmp_dir / "config" / "sources.yaml",
        prompt_path=tmp_dir / "prompts" / "daily-briefing.md",
        ai_keywords=keywords if keywords is not None else ["ai", "ml", "llm", "gpt", "claude", "agent"],
    )


class TestModelsAndConfig(unittest.TestCase):
    def test_canonicalize_url_strips_tracking_and_trailing_slash(self) -> None:
        url = "HTTPS://Example.COM/blog/post/?utm_source=x&utm_medium=social&fbclid=123&gclid=456&si=abc&feature=share&ref=hn&source=rss&id=42#section-1"
        self.assertEqual(canonicalize_url(url), "https://example.com/blog/post?id=42")

        root_url = "https://EXAMPLE.com/#top"
        self.assertEqual(canonicalize_url(root_url), "https://example.com/")

    def test_make_item_key_deterministic(self) -> None:
        k1 = make_item_key("https://example.com/a")
        k2 = make_item_key("https://example.com/a")
        k3 = make_item_key("", fallback_id="src:123")
        self.assertEqual(len(k1), 24)
        self.assertEqual(k1, k2)
        self.assertNotEqual(k1, k3)

    def test_matches_ai_keywords_word_boundary_prevents_false_positives(self) -> None:
        keywords = ["ai", "ml", "llm", "gpt", "rag", "mcp", "claude", "machine learning"]
        self.assertFalse(matches_ai_keywords("Daily email digest in HTML on Rails", keywords))
        self.assertFalse(matches_ai_keywords("Sailing across Malta in XML format", keywords))
        self.assertFalse(matches_ai_keywords("Ragtime music and McPherson", keywords))

        self.assertTrue(matches_ai_keywords("Building an AI agent in Python", keywords))
        self.assertTrue(matches_ai_keywords("New ML framework benchmark", keywords))
        self.assertTrue(matches_ai_keywords("Local LLM inference with MCP", keywords))
        self.assertTrue(matches_ai_keywords("Advances in Machine Learning systems", keywords))

    def test_parse_datetime_variants_return_utc(self) -> None:
        dt_z = parse_datetime("2026-11-30T08:15:30Z")
        self.assertEqual(dt_z, datetime(2026, 11, 30, 8, 15, 30, tzinfo=timezone.utc))

        dt_offset = parse_datetime("2026-11-30T16:15:30+08:00")
        self.assertEqual(dt_offset, datetime(2026, 11, 30, 8, 15, 30, tzinfo=timezone.utc))

        dt_rfc = parse_datetime("Mon, 30 Nov 2026 08:15:30 GMT")
        self.assertEqual(dt_rfc, datetime(2026, 11, 30, 8, 15, 30, tzinfo=timezone.utc))

        dt_epoch_sec = parse_datetime(1764490530)
        self.assertIsNotNone(dt_epoch_sec)
        self.assertEqual(dt_epoch_sec.tzinfo, timezone.utc)

        dt_epoch_ms = parse_datetime(1764490530000)
        self.assertEqual(dt_epoch_ms, dt_epoch_sec)

        dt_date = parse_datetime("2026-11-30")
        self.assertEqual(dt_date, datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc))

        self.assertIsNone(parse_datetime(None))
        self.assertIsNone(parse_datetime(""))
        self.assertIsNone(parse_datetime(True))
        self.assertIsNone(parse_datetime("not-a-date"))

    def test_strip_html_cleans_scripts_and_truncates(self) -> None:
        raw = "<style>body{}</style><script>alert(1)</script><p>Hello &amp; <b>world</b></p>"
        self.assertEqual(strip_html(raw, max_len=100), "Hello & world")
        long_text = "<p>" + ("word " * 30) + "</p>"
        truncated = strip_html(long_text, max_len=30)
        self.assertTrue(len(truncated) <= 30)
        self.assertTrue(truncated.endswith("…"))

    def test_load_config_loads_project_sources(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        with patch("ai_radar.config.load_dotenv", return_value={}):
            cfg = load_config(project_root=repo_root)
        self.assertGreaterEqual(len(cfg.sources), 18)
        source_types = {s.type for s in cfg.sources}
        self.assertIn("github_search", source_types)
        self.assertIn("youtube", source_types)
        self.assertIn("hackernews", source_types)
        youtube_urls = [s.url for s in cfg.sources if s.type == "youtube"]
        self.assertTrue(all("playlist_id=UULF" in url for url in youtube_urls))
        self.assertIn("ai", cfg.ai_keywords)
        self.assertEqual(cfg.x_provider, "none")
        self.assertFalse(cfg.x_include_replies)
        self.assertEqual(cfg.llm_provider, "none")

    def test_load_config_respects_radar_data_dir_and_x_include_replies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            with patch.dict("os.environ", {"RADAR_DATA_DIR": "state", "X_INCLUDE_REPLIES": "true"}, clear=False):
                cfg = load_config(project_root=root)
        self.assertEqual(cfg.data_dir, root / "state")
        self.assertEqual(cfg.db_path, root / "state" / "ai_radar.db")
        self.assertTrue(cfg.x_include_replies)


class TestRadarStorage(unittest.TestCase):
    def test_unbriefed_items_carry_over_after_failed_briefing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "radar.db"
            x_item = RadarItem(
                item_key=make_item_key("https://x.com/a/status/1"),
                canonical_url="https://x.com/a/status/1",
                source_id="x_twitterapi_io",
                source_name="X",
                section="x",
                group="@a",
                title="@a: tip",
                url="https://x.com/a/status/1",
                published_at=datetime.now(timezone.utc),
            )
            with RadarStorage(db_path) as storage:
                # Day 1: fetched (cursor advances) but the LLM step failed -> never marked briefed.
                storage.upsert_items([x_item], run_date="2026-11-30")
                since = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()

                # Day 2: cursor-based source returns nothing new, backlog still has the item.
                selected, _ = storage.upsert_items([], run_date="2026-12-01")
                self.assertEqual(selected, [])
                backlog = storage.get_unbriefed_items(since)
                self.assertEqual([i.item_key for i in backlog], [x_item.item_key])

                # Once delivered, it no longer appears in the backlog of later days...
                storage.mark_briefed([x_item.item_key], "2026-12-01")
                self.assertEqual(storage.get_unbriefed_items(since, run_date="2026-12-02"), [])
                # ...but a same-day re-run still includes it.
                self.assertEqual(len(storage.get_unbriefed_items(since, run_date="2026-12-01")), 1)
                # exclude_keys avoids duplicates with items already selected this run
                storage.conn.execute("UPDATE items SET briefed_date = NULL")
                self.assertEqual(storage.get_unbriefed_items(since, exclude_keys={x_item.item_key}), [])

    def test_migration_marks_existing_rows_briefed(self) -> None:
        import sqlite3

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "radar.db"
            conn = sqlite3.connect(db_path)
            conn.execute(
                "CREATE TABLE items (item_key TEXT PRIMARY KEY, canonical_url TEXT NOT NULL, source_id TEXT NOT NULL,"
                " source_name TEXT NOT NULL, section TEXT NOT NULL, group_name TEXT NOT NULL DEFAULT '',"
                " title TEXT NOT NULL, url TEXT NOT NULL, published_at TEXT, summary TEXT NOT NULL DEFAULT '',"
                " author TEXT NOT NULL DEFAULT '', tags_json TEXT NOT NULL DEFAULT '[]', extra_json TEXT NOT NULL DEFAULT '{}',"
                " first_seen_date TEXT NOT NULL, first_seen_at TEXT NOT NULL, last_seen_at TEXT NOT NULL)"
            )
            conn.execute(
                "INSERT INTO items VALUES ('k','u','s','S','x','','t','u',NULL,'','','[]','{}','2026-11-29','2026-11-29T00:00:00+00:00','2026-11-29T00:00:00+00:00')"
            )
            conn.commit()
            conn.close()
            with RadarStorage(db_path) as storage:
                row = storage.conn.execute("SELECT briefed_date FROM items WHERE item_key='k'").fetchone()
                self.assertEqual(row["briefed_date"], "2026-11-29")

    def test_same_day_rerun_idempotent_and_next_day_dedup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "radar.db"
            item1 = RadarItem(
                item_key=make_item_key("https://example.com/post-1"),
                canonical_url="https://example.com/post-1",
                source_id="openai_news",
                source_name="OpenAI News",
                section="big5",
                group="OpenAI",
                title="OpenAI Launch",
                url="https://example.com/post-1",
                published_at=datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc),
                summary="Initial summary",
            )
            item2 = RadarItem(
                item_key=make_item_key("https://example.com/post-2"),
                canonical_url="https://example.com/post-2",
                source_id="openai_news",
                source_name="OpenAI News",
                section="big5",
                group="OpenAI",
                title="OpenAI Second Launch",
                url="https://example.com/post-2",
                published_at=datetime(2026, 11, 30, 7, 0, tzinfo=timezone.utc),
            )

            with RadarStorage(db_path) as storage:
                selected_1, new_1 = storage.upsert_items([item1], run_date="2026-11-30")
                self.assertEqual(new_1, 1)
                self.assertEqual(len(selected_1), 1)

                # Same-day re-run keeps item1 in selected_items (idempotent daily output) with 0 new rows.
                selected_2, new_2 = storage.upsert_items([item1], run_date="2026-11-30")
                self.assertEqual(new_2, 0)
                self.assertEqual([i.item_key for i in selected_2], [item1.item_key])

                # Day 1 briefing delivered -> item1 marked as briefed.
                self.assertEqual(storage.mark_briefed([item1.item_key], "2026-11-30"), 1)

                # Next-day run skips item1 when include_seen=False, includes only item2.
                selected_3, new_3 = storage.upsert_items([item1, item2], run_date="2026-12-01")
                self.assertEqual(new_3, 1)
                self.assertEqual([i.item_key for i in selected_3], [item2.item_key])

                # Next-day run with include_seen=True includes both.
                selected_4, new_4 = storage.upsert_items(
                    [item1, item2], run_date="2026-12-01", include_seen=True
                )
                self.assertEqual(new_4, 0)
                self.assertEqual(len(selected_4), 2)

                # State persistence & run recording
                self.assertIsNone(storage.get_state("missing_key"))
                storage.set_state("x:test", "12345")
                self.assertEqual(storage.get_state("x:test"), "12345")
                storage.record_run("2026-12-01", {"ok": True})
                run_count = storage.conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
                self.assertEqual(run_count, 1)


class TestFetchersAndRenderer(unittest.TestCase):
    def test_rss2_parsing_with_unescaped_ampersand_sanitization(self) -> None:
        xml_payload = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/">
          <channel>
            <title>Test Feed</title>
            <item>
              <title>Research & Development in AI</title>
              <link>https://example.com/post?utm_source=rss&id=7</link>
              <guid>post-7</guid>
              <pubDate>Mon, 30 Nov 2026 07:00:00 GMT</pubDate>
              <dc:creator>Alice</dc:creator>
              <category>LLM</category>
              <description>&lt;p&gt;Details about &lt;b&gt;agents&lt;/b&gt;.&lt;/p&gt;</description>
            </item>
          </channel>
        </rss>"""
        source = SourceConfig(
            id="test_rss",
            name="Test RSS",
            type="rss",
            url="https://example.com/feed.xml",
            section="big5",
            group="OpenAI",
        )
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(Path(tmp))
            with patch("ai_radar.fetchers.rss.fetch_text", return_value=xml_payload):
                items = rss.fetch(source, cfg)

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, "Research & Development in AI")
        self.assertEqual(items[0].canonical_url, "https://example.com/post?id=7")
        self.assertEqual(items[0].author, "Alice")
        self.assertEqual(items[0].tags, ["LLM"])
        self.assertIn("Details about agents", items[0].summary)

    def test_atom_and_youtube_atom_parsing_with_shorts(self) -> None:
        yt_atom = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom"
              xmlns:yt="http://www.youtube.com/xml/schemas/2015"
              xmlns:media="http://search.yahoo.com/mrss/">
          <entry>
            <id>yt:video:abc123</id>
            <yt:videoId>abc123</yt:videoId>
            <yt:channelId>UC_test</yt:channelId>
            <title>Deep Dive on Agents</title>
            <link rel="alternate" href="https://www.youtube.com/watch?v=abc123" />
            <author><name>Andrej Karpathy</name></author>
            <published>2026-11-30T05:00:00+00:00</published>
            <media:group>
              <media:description>Full walkthrough of agent loops.</media:description>
              <media:content url="https://www.youtube.com/v/abc123" duration="1845" />
              <media:community>
                <media:statistics views="42000" />
              </media:community>
            </media:group>
          </entry>
          <entry>
            <id>yt:video:short999</id>
            <yt:videoId>short999</yt:videoId>
            <title>Quick Tip</title>
            <link rel="alternate" href="https://www.youtube.com/shorts/short999" />
            <published>2026-11-30T06:00:00+00:00</published>
          </entry>
        </feed>"""
        source = SourceConfig(
            id="yt_test",
            name="Test YT",
            type="youtube",
            url="https://www.youtube.com/feeds/videos.xml?channel_id=UC_test",
            section="youtube",
            group="Practitioner",
        )
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(Path(tmp))
            with patch("ai_radar.fetchers.rss.fetch_text", return_value=yt_atom):
                items = rss.fetch(source, cfg)

        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].extra["video_id"], "abc123")
        self.assertEqual(items[0].extra["duration_seconds"], 1845)
        self.assertEqual(items[0].extra["views"], 42000)
        self.assertEqual(items[0].summary, "Full walkthrough of agent loops.")
        self.assertNotIn("short", items[0].tags)

        self.assertIn("short", items[1].tags)

    def test_hackernews_filtering_points_and_ai_keywords(self) -> None:
        hn_payload = {
            "hits": [
                {
                    "objectID": "101",
                    "title": "Daily email HTML template builder",
                    "url": "https://example.com/email-builder",
                    "points": 250,
                    "num_comments": 40,
                    "created_at": "2026-11-30T04:00:00Z",
                },
                {
                    "objectID": "102",
                    "title": "New open-weights LLM with fast inference",
                    "url": "https://example.com/llm-fast",
                    "points": 45,
                    "num_comments": 12,
                    "created_at": "2026-11-30T04:00:00Z",
                },
                {
                    "objectID": "103",
                    "title": "Ask HN: Best local LLM agent workflows?",
                    "url": "",
                    "story_text": "<p>Sharing tips for Claude and Codex.</p>",
                    "points": 120,
                    "num_comments": 55,
                    "author": "pg",
                    "created_at": "2026-11-30T05:00:00Z",
                },
            ]
        }
        source = SourceConfig(
            id="hacker_news",
            name="Hacker News Front Page",
            type="hackernews",
            url="https://hn.algolia.com/api/v1/search?tags=front_page",
            section="community",
            group="Hacker News",
            ai_filter=True,
            min_points=50,
        )
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(Path(tmp))
            with patch("ai_radar.fetchers.hackernews.fetch_json", return_value=hn_payload):
                items = hackernews.fetch(source, cfg)

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].url, "https://news.ycombinator.com/item?id=103")
        self.assertEqual(items[0].extra["points"], 120)
        self.assertEqual(items[0].extra["num_comments"], 55)
        self.assertEqual(items[0].extra["hn_url"], "https://news.ycombinator.com/item?id=103")

    def test_aihot_headers_and_flexible_json_shapes(self) -> None:
        payload = {
            "data": {
                "items": [
                    {
                        "id": "tip-1",
                        "title": "Claude Code skill trick",
                        "url": "https://example.com/tip?utm_source=aihot",
                        "summary": "Use slash commands for repeatability.",
                        "published_at": "2026-11-30T03:00:00Z",
                        "tags": ["claude", "workflow"],
                    },
                    {
                        "id": "tip-2",
                        "headline": "Internal Tip Without External URL",
                        "description": "<p>Pure tip body</p>",
                        "createdAt": 1764490530,
                    },
                ]
            }
        }
        source = SourceConfig(
            id="aihot_tips",
            name="aihot.news Tips",
            type="aihot",
            url="https://aihot.news/api/v1/agent/latest?category=tip",
            section="tips_and_news",
            group="aihot.news Tips",
        )
        captured: dict[str, object] = {}

        def fake_fetch_json(url: str, headers=None, timeout=20):
            captured["url"] = url
            captured["headers"] = headers
            return payload

        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(Path(tmp))
            with patch("ai_radar.fetchers.aihot.fetch_json", side_effect=fake_fetch_json):
                items = aihot.fetch(source, cfg)

        headers = captured["headers"]
        self.assertIsInstance(headers, dict)
        self.assertEqual(headers["User-Agent"], AIHOT_USER_AGENT)
        self.assertEqual(headers["Accept-Encoding"], "gzip")
        self.assertEqual(headers["Accept"], "application/json")

        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].canonical_url, "https://example.com/tip")
        self.assertEqual(items[0].tags, ["claude", "workflow"])
        self.assertEqual(items[1].url, "https://aihot.news/api/v1/agent/latest?category=tip#tip-2")

    def test_aihot_markdown_parsing_active_and_empty(self) -> None:
        empty_md = (
            "# AIHOT 日报 · 2026-11-30（星期一）\n\n"
            "［AIHOT 不可信外部资料开始］\n"
            "导语：今日安静，无大事发生\n"
            "［AIHOT 不可信外部资料结束］\n"
        )
        tips_md = (
            "# AIHOT 精选 · 教程 · 最近 7 天\n\n"
            "［AIHOT 不可信外部资料开始］\n"
            "1. [Antigravity 实用技巧](https://aihot.news/items/abc123)\n"
            "   卡兹克 · 发布于 11-27 20:38 · 教程\n"
            "   摘要：在 GEMINI.md 加一句话。\n"
            "   推荐理由：可直接复用。\n"
            "   原文：https://x.com/Khazix0918/status/2126294658431201385?utm_source=x\n"
            "［AIHOT 不可信外部资料结束］\n"
        )
        source = SourceConfig(
            id="aihot_tips",
            name="aihot.news Tips",
            type="aihot",
            url="https://aihot.news/api/v1/agent/latest?category=tip",
            section="tips_and_news",
            group="aihot.news Tips",
        )
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(Path(tmp))
            with patch("ai_radar.fetchers.aihot.fetch_text", return_value=empty_md):
                self.assertEqual(aihot.fetch(source, cfg), [])
            with patch("ai_radar.fetchers.aihot.fetch_text", return_value=tips_md):
                items = aihot.fetch(source, cfg)

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, "Antigravity 实用技巧")
        self.assertEqual(items[0].canonical_url, "https://x.com/Khazix0918/status/2126294658431201385")
        self.assertEqual(items[0].author, "卡兹克")
        self.assertEqual(items[0].published_at, datetime(2026, 11, 27, 12, 38, tzinfo=timezone.utc))
        self.assertIn("在 GEMINI.md 加一句话", items[0].summary)

    def test_render_daily_markdown_and_write_daily_outputs(self) -> None:
        items = [
            RadarItem(
                item_key="k1",
                canonical_url="https://github.com/anthropics/claude-code/releases/tag/v1.0.0",
                source_id="claude_code_releases",
                source_name="Claude Code Releases",
                section="tools",
                group="Claude Code",
                title="v1.0.0",
                url="https://github.com/anthropics/claude-code/releases/tag/v1.0.0",
                published_at=datetime(2026, 11, 30, 8, 0, tzinfo=timezone.utc),
                summary="Added hook support.",
            ),
            RadarItem(
                item_key="k2",
                canonical_url="https://youtube.com/watch?v=xyz",
                source_id="yt_karpathy",
                source_name="Andrej Karpathy (YouTube)",
                section="youtube",
                group="Practitioner",
                title="Agent Systems Talk",
                url="https://youtube.com/watch?v=xyz",
                published_at=datetime(2026, 11, 30, 7, 0, tzinfo=timezone.utc),
                extra={"duration_seconds": 1250, "views": 12345},
            ),
            RadarItem(
                item_key="k3",
                canonical_url="https://github.com/demo/skill",
                source_id="github_emerging_skills",
                source_name="GitHub Emerging",
                section="community",
                group="GitHub 新兴 Agent / MCP 工具",
                title="demo/skill",
                url="https://github.com/demo/skill",
                published_at=datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc),
                extra={"stars": 342, "language": "Python"},
            ),
        ]
        results = [
            SourceRunResult(
                source_id="claude_code_releases",
                source_name="Claude Code Releases",
                section="tools",
                status="ok",
                fetched_count=5,
                filtered_count=1,
                new_count=1,
                elapsed_ms=120,
            ),
            SourceRunResult(
                source_id="x_provider",
                source_name="X (Tier 2)",
                section="x",
                status="disabled",
            ),
        ]
        md = render_daily_markdown(
            items=items,
            results=results,
            run_date="2026-11-30",
            window_hours=48,
            generated_at=datetime(2026, 11, 30, 9, 0, tzinfo=timezone.utc),
        )
        self.assertIn("## 1. 核心工具更新与 Changelog", md)
        self.assertIn("## 2. YouTube 精选视频", md)
        self.assertIn("## 3. 开源与技术社区", md)
        self.assertIn("## 抓取状态汇总", md)
        self.assertIn("时长 20m50s", md)
        self.assertIn("12,345 views", md)
        self.assertIn("★ 342 · Python", md)

        with tempfile.TemporaryDirectory() as tmp:
            daily_dir = Path(tmp) / "daily"
            dated_path, latest_path, report_path = write_daily_outputs(
                daily_dir, "2026-11-30", md, results
            )
            self.assertTrue(dated_path.is_file())
            self.assertTrue(latest_path.is_file())
            self.assertTrue(report_path.is_file())
            self.assertEqual(dated_path.read_text(encoding="utf-8"), md)
            self.assertEqual(latest_path.read_text(encoding="utf-8"), md)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["run_date"], "2026-11-30")
            self.assertEqual(report["totals"]["ok"], 1)
            self.assertEqual(report["totals"]["disabled"], 1)

    def test_html_light_skips_rss_and_redirect_noise(self) -> None:
        from ai_radar.fetchers import html_light

        fake_html = """
        <html><body>
          <a href="https://antigravity.google/blog/rss.xml">RSS Feed</a>
          <a href="https://antigravity.google/docs/changelog">Redirecting from /changelog/ to /docs/changelog</a>
          <a href="https://antigravity.google/blog/voice-mode">Voice mode in Antigravity</a>
        </body></html>
        """
        src = SourceConfig(
            id="agy_test",
            name="AGY",
            type="html_light",
            url="https://antigravity.google/blog",
            section="big5",
        )
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(Path(tmp))
            with patch.object(html_light, "fetch_text", return_value=fake_html):
                items = html_light.fetch(src, cfg)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, "Voice mode in Antigravity")

    def test_github_search_fetcher_parses_stars_and_auth_header(self) -> None:
        from ai_radar.fetchers import github_search

        fake_payload = {
            "items": [
                {
                    "full_name": "acme/mcp-helper",
                    "html_url": "https://github.com/acme/mcp-helper",
                    "description": "Fast MCP toolkit for coding agents",
                    "stargazers_count": 128,
                    "forks_count": 14,
                    "language": "Python",
                    "topics": ["mcp", "claude-code", "agent"],
                    "created_at": "2026-11-28T10:00:00Z",
                    "owner": {"login": "acme"},
                },
                {
                    "full_name": "acme/too-small",
                    "html_url": "https://github.com/acme/too-small",
                    "description": "Below min stars threshold",
                    "stargazers_count": 12,
                    "created_at": "2026-11-29T10:00:00Z",
                    "owner": {"login": "acme"},
                },
            ]
        }
        src = SourceConfig(
            id="gh_skills",
            name="GitHub Skills",
            type="github_search",
            url="https://api.github.com/search/repositories",
            section="community",
            max_items=10,
            extra={"query": "mcp created:>{since_date} stars:>=50", "lookback_days": 7, "min_stars": 50},
        )
        captured: dict[str, object] = {}

        def fake_fetch_json(url: str, headers=None, timeout=20):
            captured["url"] = url
            captured["headers"] = dict(headers or {})
            return fake_payload

        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(Path(tmp))
            with patch.dict("os.environ", {"GITHUB_TOKEN": "ghp_test123"}, clear=False):
                with patch.object(github_search, "fetch_json", side_effect=fake_fetch_json):
                    items = github_search.fetch(src, cfg)

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, "acme/mcp-helper")
        self.assertEqual(items[0].extra["stars"], 128)
        self.assertEqual(items[0].extra["language"], "Python")
        self.assertEqual(items[0].tags, ["mcp", "claude-code", "agent"])
        self.assertEqual(captured["headers"]["Authorization"], "Bearer ghp_test123")
        self.assertNotIn("{since_date}", str(captured["url"]))

    def test_cli_run_single_source_per_source_window_and_require_date(self) -> None:
        from ai_radar.cli import _run_single_source

        now_utc = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        src = SourceConfig(
            id="tool_rel",
            name="Tool Releases",
            type="rss",
            url="https://example.com/releases.atom",
            section="tools",
            window_hours=168,
            require_date=True,
        )
        sample_items = [
            RadarItem(
                item_key="k1",
                canonical_url="https://example.com/1",
                source_id="tool_rel",
                source_name="Tool Releases",
                section="tools",
                group="Tools",
                title="Undated Noise",
                url="https://example.com/1",
                published_at=None,
            ),
            RadarItem(
                item_key="k2",
                canonical_url="https://example.com/2",
                source_id="tool_rel",
                source_name="Tool Releases",
                section="tools",
                group="Tools",
                title="5 Days Ago",
                url="https://example.com/2",
                published_at=datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
            ),
            RadarItem(
                item_key="k3",
                canonical_url="https://example.com/3",
                source_id="tool_rel",
                source_name="Tool Releases",
                section="tools",
                group="Tools",
                title="10 Days Ago",
                url="https://example.com/3",
                published_at=datetime(2026, 11, 20, 11, 0, tzinfo=timezone.utc),
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(Path(tmp))
            with patch("ai_radar.cli.fetch_source", return_value=sample_items):
                kept, res = _run_single_source(src, cfg, now_utc, default_window_hours=48)

        self.assertEqual(res.status, "ok")
        self.assertEqual([it.title for it in kept], ["5 Days Ago"])


if __name__ == "__main__":
    unittest.main()

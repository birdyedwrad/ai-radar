from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai_radar.config import AppConfig
from ai_radar.fetchers import bilibili
from ai_radar.fetchers.changelog_page import parse_changelog_text, parse_markdown_changelog
from ai_radar.html_minimal import render_minimal_page, split_tag
from ai_radar.html_renderer import parse_briefing_markdown
from ai_radar.models import RadarItem, SourceConfig
from ai_radar.providers.x_provider import _tweet_to_item, filter_and_rank_x_items
from ai_radar.renderer import build_media_map, media_key


def _cfg() -> AppConfig:
    root = Path("/tmp")
    return AppConfig(project_root=root, data_dir=root, db_path=root / "r.db", daily_dir=root / "d",
                     sources_path=root / "s", prompt_path=root / "p")


class TestBilibili(unittest.TestCase):
    def _source(self) -> SourceConfig:
        return SourceConfig(id="bilibili_follow", name="B 站关注", type="bilibili", url="x", section="bilibili",
                            extra={"uploaders": [{"uid": "1", "name": "甲", "topic": "游戏"},
                                                 {"uid": "2", "name": "乙"}], "delay_seconds": 0})

    def test_parses_videos_and_skips_risk_controlled_uploader(self) -> None:
        ok = {"code": 0, "data": {"media_list": [{
            "bv_id": "BV1xx", "title": "我做了个游戏", "pubtime": 1796011200, "duration": 417,
            "cover": "http://i1.hdslb.com/a.jpg", "intro": "简介。用优惠码 ABC 打 8 折",
            "cnt_info": {"play": 1308}}]}}
        responses = {"1": ok, "2": {"code": -352, "message": "风控校验失败"}}
        fake = lambda url, **kw: responses["1" if "biz_id=1&" in url else "2"]
        with patch.object(bilibili, "fetch_json", side_effect=fake):
            items = bilibili.fetch(self._source(), _cfg())
        self.assertEqual(len(items), 1)
        it = items[0]
        self.assertEqual(it.url, "https://www.bilibili.com/video/BV1xx")
        self.assertEqual(it.extra["views"], 1308)
        self.assertEqual(it.extra["thumbnail_url"], "https://i1.hdslb.com/a.jpg")
        self.assertIn("游戏", it.tags)
        self.assertNotIn("优惠码", it.summary)

    def test_all_failed_raises_so_source_is_marked_warn(self) -> None:
        with patch.object(bilibili, "fetch_json", return_value={"code": -412}):
            with self.assertRaises(RuntimeError):
                bilibili.fetch(self._source(), _cfg())


class TestChangelog(unittest.TestCase):
    def test_full_dates_and_month_context(self) -> None:
        blocks = ["November 23, 2026", "Fixed web search count.", "Nov 2026 note",
                  "November, 2026", "Nov 24", "Update", "chat-latest snapshot updated", "Nov 19", "gpt-live-1.1"]
        entries = parse_changelog_text(blocks)
        days = [d.strftime("%Y-%m-%d") for d, _ in entries]
        self.assertEqual(days, ["2026-11-23", "2026-11-24", "2026-11-19"])
        self.assertIn("chat-latest", entries[1][1])

    def test_markdown_fallback(self) -> None:
        text = "## November 19, 2026 {% id=\"x\" %}\n* **Genie 4** GA [docs](/x)\n## November 18, 2026\n* Neon GA\n"
        entries = parse_markdown_changelog(text)
        self.assertEqual(entries[0][0], datetime(2026, 11, 19, tzinfo=timezone.utc))
        self.assertIn("Genie 4 GA docs", entries[0][1])
        self.assertNotIn("{%", entries[0][1])


class TestXCircle(unittest.TestCase):
    def test_retweet_is_attributed_and_ranked_by_original(self) -> None:
        tw = {"id": "1", "text": "RT @maker: my game", "author": {"userName": "vista8"}, "isRetweet": True,
              "createdAt": "Mon Nov 30 10:00:00 +0000 2026", "likeCount": 0,
              "retweeted_tweet": {"id": "2", "text": "I built a 3D game with Claude Code", "likeCount": 500,
                                  "author": {"userName": "maker"}}}
        item = _tweet_to_item(tw, "twitterapi_io")
        self.assertIn("转发 @maker", item.title)
        self.assertEqual(item.extra["likes"], 500)
        self.assertIn("retweet", item.tags)

    def test_filter_drops_chatter_and_link_only(self) -> None:
        def mk(text: str, likes: int) -> RadarItem:
            return RadarItem(item_key=text, canonical_url=text, source_id="x", source_name="X", section="x",
                             group="@a", title=text, url="u", published_at=None, summary=text,
                             extra={"likes": likes})
        items = [mk("https://t.co/abc", 900), mk("浣熊在我家楼上安了家，太可爱了", 800),
                 mk("用 Claude Code 写了个 Blender 插件，开源了", 10), mk("新模型的提示词技巧分享", 50)]
        kept, dropped = filter_and_rank_x_items(items, ["claude", "blender", "提示词", "模型"])
        self.assertEqual([i.summary for i in kept], ["新模型的提示词技巧分享", "用 Claude Code 写了个 Blender 插件，开源了"])
        self.assertEqual(dropped, 2)


class TestMinimalPage(unittest.TestCase):
    def test_topics_thumbnails_and_toc(self) -> None:
        md = """**早报日期：2026-12-01｜覆盖时间窗：最近 48 小时｜今日总览：测试。**

### 1. 工具技巧 / 信息差
> 来源：测试。

- **[Antigravity · 工具] 新插件**
  - **是什么**：说明。[原文](https://x.com/antigravity/status/1)

### 2. 官方点名的社区作品
> 来源：测试。

- **[@maker · 游戏] 做了个游戏**
  - **做了什么**：内容。
  - **官方怎么说**：@tripoai 转发，未附评论。[作品](https://x.com/maker/status/2) [官方原帖](https://x.com/tripoai/status/3)
"""
        item = RadarItem(item_key="k", canonical_url="", source_id="x", source_name="X", section="official_picks",
                         group="", title="t", url="https://x.com/maker/status/2", published_at=None,
                         extra={"media_urls": ["https://video.twimg.com/a.mp4", "https://pbs.twimg.com/b.jpg"]})
        media = build_media_map([item])
        self.assertEqual(media[media_key("https://twitter.com/maker/status/2/")], "https://pbs.twimg.com/b.jpg")
        doc = parse_briefing_markdown(md, fallback_date="2026-12-01")
        page = render_minimal_page(doc, media=media)
        self.assertIn('src="https://pbs.twimg.com/b.jpg"', page)
        self.assertIn('data-topic="游戏"', page)
        self.assertIn('class="toc"', page)
        self.assertIn('class="quote"', page)
        self.assertEqual(split_tag("[@MengTo · 3D建模]"), ("@MengTo", "3D"))
        self.assertEqual(split_tag("[B站 · 扎克鸡 · 游戏]"), ("B站 · 扎克鸡", "游戏"))
        self.assertEqual(split_tag("[Google Antigravity · GitHub PR 内联引用]"), ("Google Antigravity · GitHub PR 内联引用", ""))


if __name__ == "__main__":
    unittest.main()


class HfSpacesRateLimitTests(unittest.TestCase):
    def _setup(self, tmp):
        from ai_radar.config import AppConfig
        from ai_radar.models import SourceConfig
        root = Path(tmp)
        cfg = AppConfig(project_root=root, data_dir=root, db_path=root / "x.db", daily_dir=root / "daily",
                        sources_path=root / "s.yaml", prompt_path=root / "p.md")
        src = SourceConfig(id="hf_trending_spaces", name="HF", type="showcase", url="https://huggingface.co/spaces",
                           section="showcase", min_points=0, extra={"kind": "hf_spaces", "limit": 5})
        return cfg, src

    @staticmethod
    def _http_429(t="40"):
        import email.message
        import urllib.error
        h = email.message.Message()
        h["RateLimit"] = f'"api";r=0;t={t}'
        return urllib.error.HTTPError("u", 429, "Too Many Requests", h, None)

    def test_waits_for_window_then_succeeds_and_caches(self):
        from unittest import mock
        from ai_radar.fetchers import showcase
        with tempfile.TemporaryDirectory() as tmp:
            cfg, src = self._setup(tmp)
            sleeps = []
            calls = [self._http_429("40"), [{"id": "a/b", "likes": 50, "cardData": {"title": "B"}}]]

            def fake(*a, **k):
                r = calls.pop(0)
                if isinstance(r, Exception):
                    raise r
                return r

            with mock.patch.object(showcase, "fetch_json", side_effect=fake):
                items = showcase.fetch_hf_spaces(src, cfg, sleep=sleeps.append)
            self.assertEqual(sleeps, [41.0])
            self.assertEqual(len(items), 1)
            self.assertTrue((Path(tmp) / "cache" / "hf_spaces.json").is_file())

            # Next run fully rate-limited: served from cache.
            with mock.patch.object(showcase, "fetch_json", side_effect=self._http_429("500")):
                items = showcase.fetch_hf_spaces(src, cfg, sleep=sleeps.append)
            self.assertEqual(len(items), 1)
            self.assertTrue(items[0].extra.get("from_cache"))
            self.assertEqual(sleeps[-1], 75.0)

    def test_no_cache_raises_original_error(self):
        import urllib.error
        from unittest import mock
        from ai_radar.fetchers import showcase
        with tempfile.TemporaryDirectory() as tmp:
            cfg, src = self._setup(tmp)
            with mock.patch.object(showcase, "fetch_json", side_effect=self._http_429()):
                with self.assertRaises(urllib.error.HTTPError):
                    showcase.fetch_hf_spaces(src, cfg, sleep=lambda s: None)

    def test_sends_token_when_configured(self):
        from unittest import mock
        from ai_radar.fetchers import showcase
        with tempfile.TemporaryDirectory() as tmp:
            cfg, src = self._setup(tmp)
            cfg.hf_token = "hf_test"
            with mock.patch.object(showcase, "fetch_json", return_value=[]) as m:
                showcase.fetch_hf_spaces(src, cfg, sleep=lambda s: None)
            self.assertEqual(m.call_args.kwargs["headers"], {"Authorization": "Bearer hf_test"})

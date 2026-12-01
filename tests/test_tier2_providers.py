from __future__ import annotations

import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from ai_radar.config import AppConfig
from ai_radar.providers.llm_provider import _prepare_raw_for_llm, maybe_generate_briefing
from ai_radar.providers.x_provider import fetch_x_items
from ai_radar.storage import RadarStorage


def _make_config(tmp_dir: Path, **overrides) -> AppConfig:
    data_dir = tmp_dir / "data"
    prompt_path = tmp_dir / "prompts" / "daily-briefing.md"
    prompt_path.parent.mkdir(parents=True, exist_ok=True)
    prompt_path.write_text("System briefing prompt.", encoding="utf-8")

    cfg = AppConfig(
        project_root=tmp_dir,
        data_dir=data_dir,
        db_path=data_dir / "ai_radar.db",
        daily_dir=data_dir / "daily",
        sources_path=tmp_dir / "config" / "sources.yaml",
        prompt_path=prompt_path,
    )
    for key, value in overrides.items():
        setattr(cfg, key, value)
    return cfg


class TestXProvider(unittest.TestCase):
    def test_x_provider_none_is_noop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(Path(tmp), x_provider="none")
            with RadarStorage(cfg.db_path) as storage:
                with patch("ai_radar.providers.x_provider.fetch_json") as mock_fetch:
                    items, result = fetch_x_items(cfg, storage)

        self.assertEqual(items, [])
        self.assertEqual(result.status, "disabled")
        mock_fetch.assert_not_called()

    def test_twitterapi_io_incremental_since_time_and_nested_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(
                Path(tmp),
                x_provider="twitterapi_io",
                x_api_key="test-key-io",
                x_list_id="987654321",
            )
            with RadarStorage(cfg.db_path) as storage:
                storage.set_state("x:twitterapi_io:since_time", "1764480000")

                calls: list[tuple[str, dict[str, str]]] = []
                page1 = {
                    "tweets": [
                        {
                            "id": "2001",
                            "text": "1/ Launching new agent tooling today.",
                            "createdAt": "2026-11-30T08:00:00Z",
                            "author": {"userName": "AnthropicAI"},
                            "inReplyToId": "2000",
                            "parentTweet": {
                                "id": "2000",
                                "text": "Stay tuned for a developer update.",
                                "author": {"userName": "AnthropicAI"},
                            },
                            "quoted_tweet": {
                                "id": "1999",
                                "text": "MCP spec v2 draft",
                                "author": {"userName": "ClaudeDevs"},
                            },
                            "extendedEntities": {
                                "media": [
                                    {
                                        "media_url_https": "https://pbs.twimg.com/media/demo.jpg",
                                        "video_info": {
                                            "variants": [
                                                {
                                                    "content_type": "video/mp4",
                                                    "bitrate": 832000,
                                                    "url": "https://video.twimg.com/demo_hi.mp4",
                                                }
                                            ]
                                        },
                                    }
                                ]
                            },
                        }
                    ],
                    "has_next_page": True,
                    "next_cursor": "cursor-2",
                }
                page2 = {
                    "tweets": [
                        {
                            "id": "2002",
                            "text": "2/ Benchmarks and docs are live.",
                            "createdAt": "2026-11-30T08:05:00Z",
                            "author": {"userName": "ClaudeDevs"},
                        }
                    ],
                    "has_next_page": False,
                }

                def fake_fetch_json(url: str, headers=None, timeout=20):
                    calls.append((url, dict(headers or {})))
                    if "cursor=cursor-2" in url:
                        return page2
                    return page1

                with patch("ai_radar.providers.x_provider.fetch_json", side_effect=fake_fetch_json):
                    items, result = fetch_x_items(cfg, storage)

                saved_since = storage.get_state("x:twitterapi_io:since_time")

        self.assertEqual(result.status, "ok")
        self.assertEqual(result.fetched_count, 2)
        self.assertEqual(len(items), 2)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0][1]["X-API-Key"], "test-key-io")
        self.assertIn("listId=987654321", calls[0][0])
        self.assertIn("includeReplies=false", calls[0][0])
        self.assertIn("sinceTime=1764480000", calls[0][0])

        first = items[0]
        self.assertIn("parent_tweet", first.extra)
        self.assertIn("quoted_tweet", first.extra)
        self.assertIn("https://video.twimg.com/demo_hi.mp4", first.extra["media_urls"])
        self.assertIn("[回复 @AnthropicAI]", first.summary)
        self.assertIn("[引用 @ClaudeDevs]", first.summary)

        # Latest timestamp was 2026-11-30T08:05:00Z -> saved_since should be ts + 1.
        self.assertIsNotNone(saved_since)
        self.assertGreater(int(saved_since), 1764480000)

    def test_twitterapi_io_can_enable_replies_explicitly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(
                Path(tmp),
                x_provider="twitterapi_io",
                x_api_key="test-key-io",
                x_list_id="987654321",
                x_include_replies=True,
            )
            with RadarStorage(cfg.db_path) as storage:
                requested: list[str] = []

                def fake_fetch_json(url: str, headers=None, timeout=20):
                    requested.append(url)
                    return {"tweets": [], "has_next_page": False}

                with patch("ai_radar.providers.x_provider.fetch_json", side_effect=fake_fetch_json):
                    fetch_x_items(cfg, storage)

        self.assertEqual(len(requested), 1)
        self.assertIn("includeReplies=true", requested[0])

    def test_twitterapi_io_retains_page1_if_page2_hits_429(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(
                Path(tmp),
                x_provider="twitterapi_io",
                x_api_key="test-key-io",
                x_list_id="987654321",
            )
            with RadarStorage(cfg.db_path) as storage:
                page1 = {
                    "tweets": [
                        {
                            "id": "5001",
                            "text": "First page tweet",
                            "createdAt": "2026-11-30T10:00:00Z",
                            "author": {"userName": "op7418"},
                        }
                    ],
                    "has_next_page": True,
                    "next_cursor": "c2",
                }

                def fake_fetch_json(url: str, headers=None, timeout=20):
                    if "cursor=c2" in url:
                        raise urllib.error.HTTPError(
                            url, 429, "Too Many Requests", {}, io.BytesIO(b"")
                        )
                    return page1

                with patch("ai_radar.providers.x_provider.time.sleep"):
                    with patch("ai_radar.providers.x_provider.fetch_json", side_effect=fake_fetch_json):
                        items, result = fetch_x_items(cfg, storage)

        self.assertEqual(result.status, "ok")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].author, "@op7418")

    def test_socialdata_batched_self_threads_and_on_demand_parent_lookup(self) -> None:
        handles = [f"user{i}" for i in range(10)]  # > batch size (8) -> 2 batches
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(
                Path(tmp),
                x_provider="socialdata",
                x_api_key="sd-bearer-token",
                x_handles=handles,
            )
            with RadarStorage(cfg.db_path) as storage:
                storage.set_state("x:socialdata:since_time", "1764480000")
                requested_urls: list[str] = []
                auth_headers: list[str] = []

                search_batch_1 = {
                    "tweets": [
                        {
                            "id_str": "3002",
                            "full_text": "Here is the benchmark chart for the thread.",
                            "tweet_created_at": "2026-11-30T09:00:00Z",
                            "user": {"screen_name": "user0"},
                            "in_reply_to_status_id_str": "3001",
                            "quoted_status": {
                                "id_str": "2990",
                                "full_text": "Earlier release announcement",
                                "user": {"screen_name": "OpenAI"},
                            },
                        }
                    ],
                    "next_cursor": None,
                }
                search_batch_2 = {"tweets": [], "next_cursor": None}
                parent_tweet_payload = {
                    "id_str": "3001",
                    "full_text": "1/ We just released v2 of our coding agent.",
                    "tweet_created_at": "2026-11-30T08:59:00Z",
                    "user": {"screen_name": "user0"},
                }

                def fake_fetch_json(url: str, headers=None, timeout=20):
                    requested_urls.append(url)
                    auth_headers.append((headers or {}).get("Authorization", ""))
                    if "/twitter/tweets/3001" in url:
                        return parent_tweet_payload
                    if "from%3Auser8" in url:
                        return search_batch_2
                    return search_batch_1

                with patch("ai_radar.providers.x_provider.fetch_json", side_effect=fake_fetch_json):
                    items, result = fetch_x_items(cfg, storage)

                saved_since = storage.get_state("x:socialdata:since_time")

        self.assertEqual(result.status, "ok")
        self.assertEqual(len(items), 1)
        self.assertTrue(all(h == "Bearer sd-bearer-token" for h in auth_headers))
        # 2 search batches + 1 on-demand parent lookup
        self.assertEqual(len(requested_urls), 3)
        self.assertIn("filter%3Aself_threads", requested_urls[0])
        self.assertIn("since_time%3A1764480000", requested_urls[0])
        self.assertTrue(any("/twitter/tweets/3001" in u for u in requested_urls))

        self.assertEqual(items[0].extra["parent_tweet"]["id"], "3001")
        self.assertEqual(items[0].extra["quoted_tweet"]["id"], "2990")
        self.assertIn("[回复 @user0]", items[0].summary)
        self.assertIn("[引用 @OpenAI]", items[0].summary)
        self.assertGreater(int(saved_since or 0), 1764480000)


class TestLLMProvider(unittest.TestCase):
    def test_llm_provider_none_is_noop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(Path(tmp), llm_provider="none")
            raw_md = Path(tmp) / "raw.md"
            raw_md.write_text("# Raw", encoding="utf-8")
            with patch("ai_radar.providers.llm_provider.post_json") as mock_post:
                out = maybe_generate_briefing(cfg, raw_md, "2026-11-30")

        self.assertIsNone(out)
        mock_post.assert_not_called()

    def test_openai_compatible_generates_briefing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(
                Path(tmp),
                llm_provider="openai_compatible",
                llm_base_url="https://api.example.com/v1/",
                llm_api_key="llm-secret",
                llm_model="glm-4.7-flash",
            )
            cfg.daily_dir.mkdir(parents=True, exist_ok=True)
            raw_md = cfg.daily_dir / "latest-raw.md"
            raw_md.write_text("# Raw Data\n- Item 1", encoding="utf-8")

            captured: dict[str, object] = {}

            def fake_post_json(url: str, payload, headers=None, timeout=90):
                captured["url"] = url
                captured["payload"] = payload
                captured["headers"] = headers
                return {
                    "choices": [
                        {
                            "message": {
                                "content": "## 1. 五大厂重大发布与更新\n- 测试条目"
                            }
                        }
                    ]
                }

            with patch("ai_radar.providers.llm_provider.post_json", side_effect=fake_post_json):
                dated_path = maybe_generate_briefing(cfg, raw_md, "2026-11-30")

            self.assertIsNotNone(dated_path)
            assert dated_path is not None
            self.assertEqual(dated_path.name, "2026-11-30-briefing.md")
            latest_path = cfg.daily_dir / "latest-briefing.md"
            self.assertTrue(dated_path.is_file())
            self.assertTrue(latest_path.is_file())
            content = latest_path.read_text(encoding="utf-8")
            self.assertIn("五大厂重大发布与更新", content)
            self.assertEqual(dated_path.read_text(encoding="utf-8"), content)

        self.assertEqual(captured["url"], "https://api.example.com/v1/chat/completions")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer llm-secret")
        self.assertEqual(captured["payload"]["model"], "glm-4.7-flash")
        self.assertEqual(captured["payload"]["messages"][0]["content"], "System briefing prompt.")
        self.assertIn("# Raw Data", captured["payload"]["messages"][1]["content"])

    def test_prepare_raw_for_llm_strips_status_and_preserves_x_under_budget(self) -> None:
        raw = (
            "# AI Radar (2026-11-30)\n\n"
            "## 1. 核心工具更新与 Changelog\n\n- **[Tool A](https://example.com/a)**\n  - Summary A\n\n"
            "## 3. 开源与技术社区\n\n"
            + "\n".join(
                f"- **[Repo {i}](https://github.com/org/repo-{i})**\n  - {'x' * 500}"
                for i in range(40)
            )
            + "\n\n## X 动态 (Tier 2)\n\n### @op7418\n\n"
            "- **[@op7418: Workflow tip](https://x.com/op7418/status/1)**\n"
            "  - Great Claude Code trick | 媒体: https://video.twimg.com/foo.mp4\n\n"
            "## 抓取状态汇总\n\n| Source | ok |\n"
        )
        compacted = _prepare_raw_for_llm(raw, max_chars=4500)
        self.assertNotIn("抓取状态汇总", compacted)
        self.assertNotIn("video.twimg.com", compacted)
        self.assertIn("## X 动态 (Tier 2)", compacted)
        self.assertIn("Great Claude Code trick", compacted)
        self.assertLessEqual(len(compacted), 4800)

    def test_dashscope_sets_enable_thinking_false_and_extended_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _make_config(
                Path(tmp),
                llm_provider="openai_compatible",
                llm_base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
                llm_api_key="sk-qwen",
                llm_model="qwen3.8-flash",
            )
            cfg.daily_dir.mkdir(parents=True, exist_ok=True)
            raw_md = cfg.daily_dir / "latest-raw.md"
            raw_md.write_text("# Raw\n- Item", encoding="utf-8")

            captured: dict[str, object] = {}

            def fake_post_json(url: str, payload, headers=None, timeout=90):
                captured["payload"] = payload
                captured["timeout"] = timeout
                return {"choices": [{"message": {"content": "### 1. 核心工具更新\n- **[Test] Hi**"}}]}

            with patch("ai_radar.providers.llm_provider.post_json", side_effect=fake_post_json):
                maybe_generate_briefing(cfg, raw_md, "2026-11-30")

        self.assertFalse(captured["payload"]["enable_thinking"])
        self.assertEqual(captured["payload"]["max_tokens"], 12000)
        self.assertGreaterEqual(int(captured["timeout"]), 180)

    def _gemini_cfg(self, tmp: str):
        cfg = _make_config(
            Path(tmp),
            llm_provider="openai_compatible",
            llm_base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            llm_api_key="test-key",
            llm_model="gemini-4-hydrogen",
        )
        cfg.daily_dir.mkdir(parents=True, exist_ok=True)
        raw_md = cfg.daily_dir / "latest-raw.md"
        raw_md.write_text("# Raw\n- Item", encoding="utf-8")
        return cfg, raw_md

    def test_gemini_sets_low_reasoning_and_large_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg, raw_md = self._gemini_cfg(tmp)
            captured: dict[str, object] = {}

            def fake_post_json(url: str, payload, headers=None, timeout=90):
                captured["url"] = url
                captured["payload"] = dict(payload)
                captured["timeout"] = timeout
                return {"choices": [{"message": {"content": "### 1. 核心工具更新\n- **[Test] Hi**"}}],
                        "usage": {"prompt_tokens": 30000, "completion_tokens": 10000, "total_tokens": 40000}}

            with patch("ai_radar.providers.llm_provider.post_json", side_effect=fake_post_json):
                maybe_generate_briefing(cfg, raw_md, "2026-11-30")
            check = json.loads((cfg.daily_dir / "2026-11-30-briefing-check.json").read_text(encoding="utf-8"))

        self.assertEqual(captured["url"], "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions")
        self.assertEqual(captured["payload"]["reasoning_effort"], "low")
        self.assertEqual(captured["payload"]["max_tokens"], 24000)
        self.assertNotIn("enable_thinking", captured["payload"])
        self.assertGreaterEqual(int(captured["timeout"]), 300)
        self.assertIn("summary", check)

    def test_gemini_400_retry_drops_optional_fields(self) -> None:
        import urllib.error

        with tempfile.TemporaryDirectory() as tmp:
            cfg, raw_md = self._gemini_cfg(tmp)
            calls: list[dict] = []

            def fake_post_json(url: str, payload, headers=None, timeout=90):
                calls.append(dict(payload))
                if len(calls) == 1:
                    raise urllib.error.HTTPError(url, 400, "bad field", None, None)
                return {"choices": [{"message": {"content": "### 1. 核心工具更新\n- **[Test] Hi**"}}]}

            with patch("ai_radar.providers.llm_provider.post_json", side_effect=fake_post_json):
                maybe_generate_briefing(cfg, raw_md, "2026-11-30")

        self.assertEqual(len(calls), 2)
        self.assertNotIn("reasoning_effort", calls[1])
        self.assertNotIn("response_format", calls[1])
        self.assertEqual(calls[1]["max_tokens"], 24000)

    def test_usage_report_estimates_cost(self) -> None:
        from ai_radar.providers.llm_provider import _usage_report

        rep = _usage_report({"usage": {"prompt_tokens": 30000, "completion_tokens": 8000, "total_tokens": 40000}},
                            "gemini-4-hydrogen")
        # thinking gap (2000) billed as output: 0.03*1.5 + 0.01*7.5
        self.assertAlmostEqual(rep["est_usd"], 0.12, places=4)
        self.assertEqual(_usage_report({}, "x"), {})
        self.assertNotIn("est_usd", _usage_report({"usage": {"prompt_tokens": 1, "completion_tokens": 1}}, "qwen3.8-flash"))


if __name__ == "__main__":
    unittest.main()

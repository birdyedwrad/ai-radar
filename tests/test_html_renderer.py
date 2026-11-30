from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai_radar.config import AppConfig
from ai_radar.html_renderer import (
    build_daily_html,
    parse_briefing_markdown,
    parse_raw_markdown_items,
    publish_pages_site,
    render_archive_index_html,
    render_briefing_html,
)
from ai_radar.providers.llm_provider import maybe_generate_briefing

SAMPLE_BRIEFING_MD = """**早报日期：2026-11-30｜覆盖时间窗：最近 48 小时（截止 2026-11-30 08:43 UTC）｜今日总览：Google 集中发布开发工具，开源界出现高效率剪辑工具。**

### 1. 五大厂重大发布与更新
> 覆盖范围：五大厂官方动态。

- **[Google] 一句话生成安卓 App**
  - **发生了什么**：Google AI Studio 新增 Kotlin 全栈应用生成能力。
  - **有什么用**：自带模拟器与账号登录集成。[原文](https://developers.googleblog.com/example)

### 2. 官方社区演示 & 实用 AI 技巧
> 来源：GitHub Trending 与 Hacker News。

- **AutoClip：🔥 开源长视频自动切片工具**
  - **适用场景**：将播客切成短视频。
  - **核心亮点**：本地处理、支持 `MCP` 服务。[GitHub](https://github.com/zhouxiaoka/autoclip)

### 3. YouTube 精选（看点 + 时长/直链）
> 今日暂无高信号更新。

### 4. 灵感火花
1. **B 站短片选题：《两款开源工具自动做短视频》**
   - **演示脚本**：用 AutoClip 搭配画图技能生成卡片。
"""


class TestHtmlRenderer(unittest.TestCase):
    def test_parse_briefing_markdown_extracts_sections_and_strips_emoji(self) -> None:
        doc = parse_briefing_markdown(SAMPLE_BRIEFING_MD, fallback_date="2026-11-30")
        self.assertEqual(doc.date, "2026-11-30")
        self.assertEqual(doc.window_text, "最近 48 小时（截止 2026-11-30 08:43 UTC）")
        self.assertIn("Google 集中发布开发工具", doc.overview)
        self.assertEqual(len(doc.sections), 4)
        self.assertEqual(doc.sections[0].index_num, "02")
        self.assertEqual(doc.sections[0].items[0].tag, "Google")
        self.assertEqual(doc.sections[0].items[0].links[0].url, "https://developers.googleblog.com/example")
        self.assertNotIn("🔥", doc.sections[1].items[0].title)
        self.assertEqual(len(doc.sections[2].items), 0)
        self.assertEqual(doc.curated_count, 3)

    def test_render_briefing_html_respects_swiss_constraints(self) -> None:
        doc = parse_briefing_markdown(SAMPLE_BRIEFING_MD, fallback_date="2026-11-30")
        page = render_briefing_html(doc)

        # Swiss tokens present
        self.assertIn("#F4F1EA", page)
        self.assertIn("#111111", page)
        self.assertIn("#DA291C", page)
        self.assertIn("tabular-nums", page)
        self.assertIn("prefers-reduced-motion", page)
        self.assertIn("今日暂无高信号更新", page)

        # Negative list: no emojis, no shadows, no gradients, no CDN links
        self.assertNotIn("🔥", page)
        self.assertNotIn("box-shadow", page)
        self.assertNotIn("linear-gradient", page)
        self.assertNotIn("https://fonts.googleapis.com", page)

    def test_build_daily_html_writes_json_html_and_archive_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            daily_dir = Path(tmp) / "daily"
            daily_dir.mkdir(parents=True, exist_ok=True)
            md_path = daily_dir / "2026-11-30-briefing.md"
            md_path.write_text(SAMPLE_BRIEFING_MD, encoding="utf-8")
            (daily_dir / "2026-11-30-raw.md").write_text("# raw", encoding="utf-8")

            json_path, dated_html, latest_html, index_html = build_daily_html(md_path, daily_dir=daily_dir)
            self.assertTrue(json_path.is_file())
            self.assertTrue(dated_html.is_file())
            self.assertTrue(latest_html.is_file())
            self.assertTrue(index_html.is_file())

            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["date"], "2026-11-30")
            self.assertEqual(payload["curated_count"], 3)

            index_text = index_html.read_text(encoding="utf-8")
            self.assertIn("2026-11-30-briefing.html", index_text)
            self.assertIn("2026-11-30-raw.md", index_text)

    def test_render_archive_index_handles_empty(self) -> None:
        html_empty = render_archive_index_html([])
        self.assertIn("尚无已生成的早报", html_empty)
        self.assertIn("disabled", html_empty)

    def test_llm_provider_automatically_generates_html_and_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            daily_dir = root / "data" / "daily"
            daily_dir.mkdir(parents=True, exist_ok=True)
            raw_md = daily_dir / "latest-raw.md"
            raw_md.write_text("# raw", encoding="utf-8")
            prompt_path = root / "prompts" / "daily-briefing.md"
            prompt_path.parent.mkdir(parents=True, exist_ok=True)
            prompt_path.write_text("prompt", encoding="utf-8")

            cfg = AppConfig(
                project_root=root,
                data_dir=root / "data",
                db_path=root / "data" / "radar.db",
                daily_dir=daily_dir,
                sources_path=root / "config" / "sources.yaml",
                prompt_path=prompt_path,
                llm_provider="openai_compatible",
                llm_base_url="https://api.example.com/v1",
                llm_api_key="test-key",
                llm_model="test-model",
            )
            fake_resp = {"choices": [{"message": {"content": SAMPLE_BRIEFING_MD}}]}
            with patch("ai_radar.providers.llm_provider.post_json", return_value=fake_resp):
                out_md = maybe_generate_briefing(cfg, raw_md, "2026-11-30")

            self.assertIsNotNone(out_md)
            self.assertTrue((daily_dir / "2026-11-30-briefing.html").is_file())
            self.assertTrue((daily_dir / "latest-briefing.html").is_file())
            self.assertTrue((daily_dir / "index.html").is_file())

    def test_sub_bullet_bold_with_parenthetical_does_not_leak_asterisks(self) -> None:
        md = """**早报日期：2026-11-30｜覆盖时间窗：最近 48 小时｜今日总览：测试解析。**

### 1. 核心工具更新 & X 社区实操
- **[HN 高赞] 社区热议**
  - **安全论文警示：VLM 可能被植入后门**（226 赞）：下载微调权重需谨慎。[论文](https://arxiv.org/abs/2611.27425)
"""
        doc = parse_briefing_markdown(md, fallback_date="2026-11-30")
        page = render_briefing_html(doc)
        self.assertNotIn("**", page)
        self.assertIn("226 赞", page)
        self.assertIn("下载微调权重需谨慎", page)

    def test_publish_pages_site_writes_index_archive_and_nojekyll(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            daily_dir = root / "daily"
            publish_dir = root / "site"
            daily_dir.mkdir(parents=True, exist_ok=True)
            md_path = daily_dir / "2026-11-30-briefing.md"
            md_path.write_text(SAMPLE_BRIEFING_MD, encoding="utf-8")
            (daily_dir / "2026-11-30-raw.md").write_text("# raw", encoding="utf-8")
            build_daily_html(md_path, daily_dir=daily_dir)

            index_html, archive_html = publish_pages_site(daily_dir, publish_dir)
            self.assertTrue((publish_dir / ".nojekyll").is_file())
            self.assertTrue((publish_dir / "2026-11-30-briefing.html").is_file())
            self.assertTrue((publish_dir / "2026-11-30-raw.md").is_file())

            index_text = index_html.read_text(encoding="utf-8")
            archive_text = archive_html.read_text(encoding="utf-8")
            self.assertIn("https://aihot.news/", index_text)
            self.assertIn('href="archive.html"', index_text)
            self.assertIn('href="index.html"', archive_text)

    def test_parses_unbulleted_bold_items_and_field_lines_from_qwen(self) -> None:
        md = """**早报日期：2026-11-30｜覆盖时间窗：最近 48 小时｜今日总览：工具与长视频更新。**

### 1. 核心工具更新 & X 社区实操

**[Codex] 0.174.0-alpha.9 进入 alpha 迭代**
**发生了什么**：Codex CLI 发布预发布版本。[原文](https://github.com/openai/codex/releases/tag/rust-v0.174.0-alpha.9)
**有什么用**：可提前测试新命令。

### 2. GitHub 新工具 & HN 硬核讨论

#### [GitHub] Superpowers：可组合技能框架
**适用场景**：固化 Agent 工作流。
**核心亮点**：兼容多款编程 Agent。[GitHub](https://github.com/obra/superpowers)

### 3. YouTube 精选（看演示 / 傍晚健身纯听）

**[傍晚健身纯听] Latent Space｜Qwenputer**
（时长未知；[观看直链](https://www.youtube.com/watch?v=FE8To1gW1Jw)）
**核心看点**：把文件系统和 Agent 循环编译进模型权重。
"""
        doc = parse_briefing_markdown(md, fallback_date="2026-11-30")
        self.assertEqual([len(s.items) for s in doc.sections], [1, 1, 1])
        self.assertEqual(doc.sections[0].items[0].tag, "Codex")
        self.assertEqual(doc.sections[0].items[0].points[0].label, "发生了什么")
        self.assertEqual(doc.sections[1].items[0].tag, "GitHub")
        self.assertEqual(doc.sections[2].items[0].meta, "时长未知")
        self.assertEqual(
            doc.sections[2].items[0].links[0].url,
            "https://www.youtube.com/watch?v=FE8To1gW1Jw",
        )
        page = render_briefing_html(doc)
        self.assertNotIn("**", page)

    def test_parse_raw_markdown_items_and_render_explorer(self) -> None:
        raw_md = """# AI Radar 每日原始情报 (2026-11-30)

## 1. 核心工具更新与 Changelog

### OpenAI Codex

- **[0.174.0-alpha.9](https://github.com/openai/codex/releases/tag/v1)**
  - OpenAI Codex CLI Releases · 2026-11-30 01:00 UTC
  - Alpha release notes.

## 3. 开源与技术社区

### GitHub Trending

- **[obra/superpowers](https://github.com/obra/superpowers)**
  - GitHub Trending (Daily)
  - Agentic skills framework.

### Hacker News 热议

- **[Claude cryptanalysis](https://news.ycombinator.com/item?id=1)**
  - Hacker News Front Page · 464 pts / 403 comments

## X 动态 (Tier 2)

### @vista8

- **[@vista8: 4 Obsidian plugins 🔥](https://x.com/vista8/status/1)**
  - X (twitterapi_io) · 2026-11-30 07:38 UTC
  - Built 4 Antigravity plugins | 媒体: https://pbs.twimg.com/a.jpg

## 抓取状态汇总
| a | b |
"""
        raw_items = parse_raw_markdown_items(raw_md)
        self.assertEqual([it.category for it in raw_items], ["tools", "github", "hn", "x"])
        self.assertNotIn("🔥", raw_items[3].title)
        self.assertNotIn("pbs.twimg.com", raw_items[3].summary)

        doc = parse_briefing_markdown(SAMPLE_BRIEFING_MD, fallback_date="2026-11-30")
        page = render_briefing_html(doc, raw_items=raw_items)
        self.assertIn("全量原始情报速览", page)
        self.assertIn("全量捕获", page)
        self.assertIn("X 社区", page)
        self.assertIn("obra/superpowers", page)
        self.assertNotIn("🔥", page)
        self.assertNotIn("box-shadow", page)


if __name__ == "__main__":
    unittest.main()

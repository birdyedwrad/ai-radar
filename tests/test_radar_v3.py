from __future__ import annotations

import json
from pathlib import Path
import unittest

from ai_radar.html_radar import render_radar_page
from ai_radar.radar_schema import check_radar, load_taxonomy, normalize_facets, parse_llm_json, to_markdown

PROFILE = Path(__file__).resolve().parents[1] / "config" / "profile.yaml"
RAW = """- **[@MengTo: game](https://x.com/MengTo/status/1)**
  - 1,501 likes
  - 官方点名: @tripoai（转发） · [官方原帖](https://x.com/tripoai/status/2)
- **[Claude Code 2.1](https://github.com/anthropics/claude-code/releases/tag/v2.1)**
"""
LLM = {
    "date": "2026-12-01",
    "window_text": "最近 48 小时（截止 2026-12-01 00:00 UTC）",
    "overview": "社区用 Tripo 做游戏。",
    "summaries": {"works": ["今天的游戏都用 Tripo 做角色"]},
    "routes": ["Tripo 生成角色 → three.js 搭场景 → Codex 写逻辑"],
    "entries": [
        {"kind": "work", "top": True, "category": "游戏", "pipeline": ["Tripo 生成角色", "three.js 搭场景", "Codex 写逻辑"], "title": "赛博朋克驾驶游戏", "source": "@MengTo", "summary": "1,501 赞的 three.js 游戏",
         "how": "角色用 Tripo 生成", "endorsement": "@tripoai 转发并称赞其作为游戏开发示范", "why": "你想做 AI 游戏",
         "uses": ["游戏", "3D建模"], "models": ["Tripo 3D", "GPT-6.2 Astra"], "agents": ["Codex CLI"],
         "links": [{"label": "作品", "url": "https://x.com/MengTo/status/1"}, {"label": "官方原帖", "url": "https://x.com/tripoai/status/2"}]},
        {"kind": "tip", "title": "编造的技巧", "source": "某人", "summary": "9,999 赞", "uses": ["工作流"],
         "links": [{"label": "原文", "url": "https://example.com/fake"}]},
        {"kind": "update", "title": "Claude Code 2.1", "source": "Claude Code", "summary": "新版本", "uses": [],
         "agents": ["claude code"], "links": [{"label": "原文", "url": "https://github.com/anthropics/claude-code/releases/tag/v2.1"}]},
    ],
    "agent_cards": [{"agent": "claude code", "change": "2.1 发布", "tip": "", "links": [{"label": "原文", "url": "https://github.com/anthropics/claude-code/releases/tag/v2.1"}]},
                    {"agent": "Codex", "change": "编造", "links": [{"label": "原文", "url": "https://fake.example/x"}]}],
    "actions": [{"title": "复刻驾驶游戏", "use": "游戏", "direction": "内容选题", "time": "一个周末", "first_step": "打开作品看视频",
                 "links": [{"label": "基于", "url": "https://x.com/MengTo/status/1"}]}],
}


class TestRadarV3(unittest.TestCase):
    def _doc(self):
        doc = parse_llm_json("```json\n" + json.dumps(LLM, ensure_ascii=False) + "\n```", "2026-12-01")
        normalize_facets(doc, load_taxonomy(PROFILE))
        return check_radar(doc, RAW)

    def test_parse_normalize_and_check(self) -> None:
        doc = self._doc()
        titles = [e.title for e in doc.entries]
        self.assertEqual(titles, ["赛博朋克驾驶游戏", "Claude Code 2.1"])  # fake link removed
        work = doc.entries[0]
        self.assertEqual(work.uses, ["游戏", "3D"])
        self.assertEqual(work.models, ["Tripo", "GPT"])
        self.assertEqual(work.agents, ["Codex"])
        self.assertEqual(work.endorsement, "@tripoai 转发，未附评论。")  # invented praise overwritten
        self.assertEqual(doc.entries[1].uses, ["工作流"])  # default for updates
        self.assertEqual(doc.entries[1].agents, ["Claude Code"])
        self.assertEqual([c.agent for c in doc.agent_cards], ["Claude Code"])
        self.assertIn("删除 1 条", doc.check_summary)
        self.assertEqual(doc.number_warnings, [])
        self.assertIn("赛博朋克驾驶游戏", to_markdown(doc))

    def test_copy_text_has_title_and_links(self) -> None:
        from ai_radar.html_radar import copy_text
        from ai_radar.radar_schema import Link
        text = copy_text("**用 Claude** 做 `3D` 游戏", [Link("作品", "https://x.com/a/1"), Link("", "https://b.com")])
        self.assertEqual(text, "用 Claude 做 3D 游戏\n作品：https://x.com/a/1\n原文：https://b.com")

    def test_page_has_tabs_filters_wall_and_aihot_links(self) -> None:
        doc = self._doc()
        page = render_radar_page(doc, taxonomy=load_taxonomy(PROFILE),
                                 media={"x.com/mengto/status/1": "https://pbs.twimg.com/a.jpg"})
        self.assertIn('data-use="游戏"', page)
        self.assertIn('role="tablist"', page)
        self.assertIn('data-k="model" data-v="Tripo"', page)
        self.assertIn('data-k="agent" data-v="Codex"', page)
        self.assertIn('class="wall"', page)
        self.assertIn('src="https://pbs.twimg.com/a.jpg"', page)
        self.assertIn("https://aihot.news/resets", page)
        self.assertIn('class="ext" href="https://aihot.news/"', page)
        self.assertRegex(page, r"约 <b>\d+</b> 分钟读完")
        self.assertIn('class="copy"', page)
        self.assertIn("navigator.clipboard", page)

        self.assertIn("今天先看这 3 条", page)
        self.assertNotIn("编造", page)
        self.assertIn('class="tg tg-use"', page)
        self.assertIn('class="tg tg-plat">X<', page)
        self.assertIn('data-k="plat" data-v="X"', page)
        self.assertIn("技术路线", page)
        self.assertIn("今日技术路线", page)
        self.assertIn("AI 游戏</b><span class=\"cnt\">1</span> 个", page)

    def test_platform_and_category(self) -> None:
        from ai_radar.radar_schema import platform_of, _work_category
        self.assertEqual(platform_of("https://www.youtube.com/watch?v=1"), "YouTube")
        self.assertEqual(platform_of("https://www.bilibili.com/video/BV1"), "B站")
        self.assertEqual(platform_of("https://maker.taptap.cn/x"), "TapTap")
        self.assertEqual(platform_of("https://developers.googleblog.com/x"), "网站")
        self.assertEqual(_work_category("3D 建模"), "3D")
        self.assertEqual(_work_category("音乐"), "音乐")
        self.assertEqual(_work_category("一个很长很长的奇怪分类名"), "其他")


if __name__ == "__main__":
    unittest.main()


class TestBackfill(unittest.TestCase):
    def test_every_showcase_source_represented_then_picks_fill(self) -> None:
        from ai_radar.radar_schema import RadarDoc, backfill_works
        raw = """## 1. 官方点名的社区作品

### 官方点名的社区作品

- **[@maker: cool game](https://x.com/maker/status/1)**
  - summary one
- **[@maker2: cool anim](https://x.com/maker2/status/2)**
  - summary two

## 2. 可以直接试的 AI 作品与应用（HF Spaces / Product Hunt / TapTap / B站）

### Hugging Face Spaces

- **[Wan Video (a/wan)](https://huggingface.co/spaces/a/wan)**
  - video demo

### TapTap 制造

- **[《翡翠》](https://www.taptap.cn/app/1)**
  - ai game
"""
        doc = RadarDoc(date="2026-12-01")
        added = backfill_works(doc, raw, target=3)
        self.assertEqual(added, 3)
        plats = [e.platform for e in doc.entries]
        self.assertEqual(plats[:2], ["Hugging Face", "TapTap"])
        self.assertEqual(doc.entries[1].category, "游戏")
        self.assertEqual(doc.entries[2].links[0].url, "https://x.com/maker/status/1")

from __future__ import annotations

import unittest

from ai_radar.briefing_check import check_briefing
from ai_radar.html_renderer import parse_briefing_markdown

RAW = """## 1. 官方点名的社区作品
- **[@maker: armored truck](https://x.com/maker/status/555)**
  - 669 likes
  - 官方点名: @googledevs（官方精选） · [官方原帖](https://x.com/googledevs/status/2)
## 2. 开源与技术社区
- **[good/tool](https://github.com/good/tool)**
  - ★ 1,442 · Rust
"""

BRIEFING = """**早报日期：2026-12-01｜覆盖时间窗：最近 48 小时（截止 2026-12-01 00:00 UTC）｜今日总览：官方精选了一辆 3D 卡车。**

### 1. 工具技巧 / 信息差
> 来源：官方号动态。

- **[Gemini API] 编造的更新**
  - **是什么**：不存在的功能。
  - **为什么值得知道**：无。[原文](https://ai.google.dev/fake-page)

### 2. 官方点名的社区作品
> 来源：官方点名。

- **[@maker · 3D] 用 swarm 做了一辆装甲车**
  - **做了什么**：3D 装甲卡车，669 likes。
  - **官方怎么说**：@googledevs（官方精选）。
  - **用了什么**：素材未说明。[作品](https://x.com/maker/status/555) [官方原帖](https://x.com/googledevs/status/2)

### 3. 我的圈子
> 来源：GitHub。

- **[good/tool · 工具] 一个好工具**
  - **要点**：★ 9,999 · Rust。[GitHub](https://github.com/good/tool)

### 4. 我能怎么用
> 3 条。

1. **《照着做一辆卡车》**（方向：内容选题；预计耗时：半天）
   - **基于**：[作品](https://x.com/maker/status/555)
   - **第一步**：打开链接看视频。

### 5. 速览
> 一行一条。

- **[good/tool] 新版本** [原文](https://github.com/good/tool)
"""


class TestBriefingCheck(unittest.TestCase):
    def test_removes_items_with_unknown_links_and_flags_numbers(self) -> None:
        cleaned, report = check_briefing(BRIEFING, RAW)
        self.assertNotIn("编造的更新", cleaned)
        self.assertIn("用 swarm 做了一辆装甲车", cleaned)
        self.assertEqual(len(report.removed_items), 1)
        self.assertTrue(any("9,999" in w for w in report.number_warnings))
        self.assertFalse(any("669" in w for w in report.number_warnings))
        self.assertIn("### 1. 工具技巧", cleaned)  # section headings survive

    def test_new_layout_parses_into_five_sections(self) -> None:
        cleaned, _ = check_briefing(BRIEFING, RAW)
        doc = parse_briefing_markdown(cleaned, fallback_date="2026-12-01")
        self.assertEqual([s.key for s in doc.sections], ["tips", "picks", "circle", "actions", "brief"])
        picks = doc.sections[1]
        self.assertEqual(len(picks.items), 1)
        self.assertTrue(any(lk.url == "https://x.com/googledevs/status/2" for lk in picks.items[0].links))
        self.assertEqual(len(doc.sections[3].items), 1)


if __name__ == "__main__":
    unittest.main()

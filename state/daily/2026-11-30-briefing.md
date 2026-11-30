**早报日期：2026-11-30｜覆盖时间窗：最近 48 小时（截止 2026-11-30 11:10 UTC）｜今日总览：智能体技能与本地工具密集上新，长视频补位。**

### 1. 核心工具更新 & X 社区实操

**[Codex] 0.174.0-alpha.9 进入 alpha 迭代**
**发生了什么**：OpenAI Codex CLI 发布 0.174.0-alpha.9，属于 Rust 版本线的预发布更新。 [原文](https://github.com/openai/codex/releases/tag/rust-v0.174.0-alpha.9)
**有什么用**：跟进 Codex CLI 可观察后续稳定版是否带来新命令、模型路由或 Agent 工作流变化。

**[Antigravity] MCP Apps 与插件生态进入产品主线**
**发生了什么**：Google Antigravity 博客宣布把 MCP Apps 带入 Antigravity，并扩展插件生态。 [原文](https://antigravity.google/blog/mcp-apps-in-antigravity) · [原文](https://antigravity.google/blog/plugin-ecosystem-momentum)
**有什么用**：如果已在用 Antigravity / Gemini CLI，可优先验证 MCP Apps 是否能替代部分自定义插件，降低 Agent 接入外部工具的重复开发。

### 2. GitHub 新工具 & HN 硬核讨论

**[GitHub] Superpowers：给编码 Agent 装上可组合技能框架**
**适用场景**：解决 Agent 每次都要重新解释流程、不会稳定遵循开发方法的问题。
**核心亮点**：项目把“技能 + 初始指令”做成框架，兼容 Claude Code、Antigravity、Codex、Cursor，适合沉淀团队级 Agent 工作流。 [GitHub](https://github.com/obra/superpowers)

**[GitHub] last30days-skill：让 Agent 按真实社区信号做研究**
**适用场景**：产品调研、热点复盘、竞品观察时，需要把 Reddit、X、YouTube、HN、Polymarket 等信号合成摘要。
**核心亮点**：它不是普通搜索，而是用点赞、收藏、真实资金等信号排序，可作为 Claude Code / Agent 的 `/last30days` 类研究技能。 [GitHub](https://github.com/mvanhorn/last30days-skill)

**[GitHub] diagram-design：用 Agent Skill 输出可编辑 HTML/SVG 图表**
**适用场景**：写方案、做汇报、画架构图时，不想让 AI 生成丑陋 Mermaid 图。
**核心亮点**：提供 52 种图表类型，输出自包含 HTML + SVG，可接入 Claude Code、Codex、Cursor 等编码 Agent。 [GitHub](https://github.com/cathrynlavery/diagram-design)

**[HN] TrojanMaxxing：用权重空间编程一次性移除 VLM 后门**
**适用场景**：大模型安全、后门检测与模型供应链审计。
**核心亮点**：论文提出直接修改权重空间来清除 VLM 后门，HN 235 分、73 条评论，适合关注模型安全的工程师跟进。 [原文](https://arxiv.org/abs/2611.27425) · [HN讨论](https://news.ycombinator.com/item?id=50689903)

### 3. YouTube 精选（看演示 / 傍晚健身纯听）

**[傍晚健身纯听] Latent Space｜把 BabyAGI 塞进 Qwen：Qwenputer 与模型内计算机**
（时长未知；[观看直链](https://www.youtube.com/watch?v=FE8To1gW1Jw)）
**核心看点**：访谈围绕“在模型权重里放文件系统、CPU、Agent 循环”的极端实验，适合理解 Agent 与模型内部表征的边界。

**[傍晚健身纯听] Dwarkesh Patel｜关于 AI 现状的诚实对话：2029 前智能爆炸有多可能？**
（时长未知；[观看直链](https://www.youtube.com/watch?v=TbKkN1cesTo)）
**核心看点**：Ege Erdil 与 Daniel Kokotajlo 对 AI 能力跃迁概率分歧清晰，适合建立对近期智能体 / AGI 风险的判断框架。

**[看演示] IndyDevDan｜Meta Software Factory：让 Agent 搭建自己的小型软件工厂**
（时长未知；[观看直链](https://www.youtube.com/watch?v=PuHDu3Kn8sQ)）
**核心看点**：核心观点是人不应永远在 loop 里，而是构建能持续生成、部署、修复小软件系统的系统，适合做 Agent 工程化参考。

### 4. 灵感火花

1. **B 站短片选题：《别再让 Agent 只会聊天：给它装一个“最近30天研究技能”》**
**演示脚本**：用 last30days-skill 对“Claude Code Skills”做 30 秒演示：输入主题，输出 Reddit、X、HN 高赞信号合成摘要，对比普通搜索的噪音。

2. **轻量小项目 / Skill 点子：《把 Superpowers 和 diagram-design 拼成个人 Agent 工具箱》**
**MVP 思路**：先用 Superpowers 固化“需求拆解—编码—测试—汇报”流程，再挂上 diagram-design 自动生成架构图，形成可复用的开发 Agent Skill。

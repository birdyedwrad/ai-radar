**早报日期：2026-12-21｜最近 48 小时（截止 2026-12-20 23:18 UTC）｜今日总览：今天社区聚焦本地运行 AI 与技能库，Codex 连发两个 alpha 版本，HN 热议 Gemini 聊天标题泄露。**

## 作品墙

- **[HiveForensics-AI/knolo-core · 工作流 · 小工具 · MCP] 无需向量数据库的本地 AI 知识共享框架 knolo-core**
  - **内容**：开源的 AI Agent 知识共享框架，将知识打包为可验证的便携镜像，本地优先且结果确定，无需向量数据库。
  - **怎么做的**：使用 JavaScript 编写，支持按摘要固定版本并在本地通过 MCP 挂载。
  - **为什么推给你**：本地轻量管理设计资料与剧本设定，方便在多个工具间复用。
  - [GitHub](https://github.com/HiveForensics-AI/knolo-core)
- **[@PETER (Product Hunt) · 小工具 · 工作流] Tarry：完全运行在你自己电脑上的个人 AI 助手**
  - **内容**：Product Hunt 新上线的 AI 应用，主打在用户自己的个人电脑上本地运行个人助手。
  - **为什么推给你**：适合需要本地隐私保护的日常辅助场景。
  - [作品](https://www.producthunt.com/products/tarry)
- **[antirez/ds4 · 小工具 · 趋势 · DeepSeek] antirez 开源 DeepSeek 4 本地推理引擎 ds4**
  - **内容**：DwarfStar (ds4) 是专为 DeepSeek 4 Flash 和 PRO 打造的原生本地推理引擎，旨在让消费级硬件也能高效运行大模型。
  - **怎么做的**：使用 C 语言编写，支持 Metal、CUDA 和 ROCm 硬件加速。
  - **为什么推给你**：消费级硬件本地跑大模型的新选择，适合关注本地工作流。
  - [GitHub](https://github.com/antirez/ds4)
- **[HKUDS/Vibe-Trading · 趋势] 个人交易助手 Vibe-Trading 登上 GitHub 热榜**
  - **内容**：港大团队开源的个人交易 Agent，主打通过一条命令为 AI 助手赋予完整的交易分析与执行能力。
  - **怎么做的**：基于 Python 开发，提供多语言文档与技术报告。
  - **为什么推给你**：了解社区如何用单命令封装复杂垂直领域的 Agent。
  - [GitHub](https://github.com/HKUDS/Vibe-Trading)
- **[0x4m4/hexstrike-ai · 趋势 · Claude · GPT · MCP] HexStrike AI：让 AI 自动调用 150+ 安全工具**
  - **内容**：开源的高级 MCP 服务器，允许 Claude、GPT 等模型自主运行 150 多种网络安全工具进行自动化渗透测试与漏洞发现。
  - **怎么做的**：基于 Python 构建，通过 MCP 协议连接大模型与安全工具。
  - **为什么推给你**：展示 MCP 在连接大量专业命令行工具上的扩展能力。
  - [GitHub](https://github.com/0x4m4/hexstrike-ai)
- **[Sudhendra/pretrain-index · 趋势 · 小工具 · MCP] pretrain-index：大模型预训练知识库与轻量图谱**
  - **内容**：Markdown 优先的预训练知识库与轻量级图谱，收录 354 份规范、1,450 条关联边、24 家前沿实验室及 1,104 个已验证信源。
  - **怎么做的**：使用 TypeScript 构建，提供 REST/Scalar API 与 MCP 接口。
  - **为什么推给你**：适合做技术向内容选题时快速检索大模型信源。
  - [GitHub](https://github.com/Sudhendra/pretrain-index)
- **[deepseek-ai/3fs · 趋势 · DeepSeek] DeepSeek 开源高性能分布式文件系统 3FS**
  - **内容**：DeepSeek 开源的高性能分布式文件系统 3FS 登上 Hacker News 首页，获得 226 点赞与 46 条讨论。
  - **为什么推给你**：关注 DeepSeek 团队在底层基础设施上的开源动作。
  - [GitHub](https://github.com/deepseek-ai/3fs) [HN讨论](https://news.ycombinator.com/item?id=50979897)

## 技巧

- **[sickn33/agentic-awesome-skills · 工作流 · 小工具 · Claude Code · Codex · Cursor · Gemini CLI · MCP] 3,800+ 个可复用 AI 技能库，支持 Claude Code 与 Codex**
  - **内容**：收录超过 3,823 个可复用 AI Agent 技能，新增 AAS Core 支持本地目录发现、自主选择与计划预览，兼容命令行、插件与扩展接口。
  - **怎么做的**：支持 Claude Code、Codex、Cursor 和 Gemini CLI，可通过命令行或 MCP 接入。
  - **为什么推给你**：直接扩充你日常使用的 AI 编程工具技能库，省去重复写提示词。
  - [GitHub](https://github.com/sickn33/agentic-awesome-skills)

## 更新

- **[OpenAI Codex · 工作流 · Codex] OpenAI Codex 连发 0.180.0-alpha.11 与 alpha.12**
  - **内容**：OpenAI Codex CLI 在 12 月 20 日连续发布了 rust-v0.180.0-alpha.11 和 0.180.0-alpha.12 两个预览版本。
  - **为什么推给你**：跟踪常用 AI 编程工具的 Rust 版本迭代节奏。
  - [原文](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.12)

## 观点

- **[Hacker News · 趋势 · Gemini] 开发者发现可实时获取所有人的 Gemini 聊天标题**
  - **内容**：一篇关于获取所有人 Gemini 聊天标题实时数据流的漏洞披露文章登上 HN 首页，引发 70 条评论讨论。
  - **为什么推给你**：提醒创作者在使用云端 AI 工具时注意隐私与未公开创意的保护。
  - [原文](https://paul.koeck.dev/writeups/gemini-chat-titles) [HN讨论](https://news.ycombinator.com/item?id=50980867)
- **[LEXUGE/robotic · 趋势 · Claude] 如何屏蔽 Anthropic 爬虫访问你的网站**
  - **内容**：在 GitHub 上提供屏蔽 Anthropic 流量的工具项目登上 HN 首页，引发 1,333 点赞和 568 条激烈讨论。
  - **为什么推给你**：反映创作者与站长对 AI 爬虫抓取数据的持续博弈。
  - [GitHub](https://github.com/LEXUGE/robotic) [HN讨论](https://news.ycombinator.com/item?id=50976255)
- **[Hacker News · 趋势] Cloudflare 拦截试图躲避浏览器指纹追踪的用户**
  - **内容**：关于 Cloudflare 拦截试图规避指纹识别用户的截图讨论登上 HN 首页，获 629 点赞与 319 条评论。
  - **为什么推给你**：使用自动化工具抓取网页设计素材时需留意反爬策略升级。
  - [原文](https://lemmy.ml/pictrs/image/62b066e7-d3b4-43c0-b8a2-b4b4f6d5fe2f.jpeg) [HN讨论](https://news.ycombinator.com/item?id=50975635)

## Agent 工具动态

- **Codex**：连发 rust-v0.180.0-alpha.11 与 0.180.0-alpha.12 两个预览版，持续推进 Rust 版 CLI 迭代。；技巧：可搭配 agentic-awesome-skills 技能库直接扩展 Codex 的可用任务模板。 [原文](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.12)

## 我能怎么用

1. **给 Claude Code 或 Codex 装上现成技能库**（改进工作流；30 分钟）
   - **第一步**：打开 https://github.com/sickn33/agentic-awesome-skills 查看支持 Claude Code / Codex 的安装说明并挑 2 个技能试用。
2. **用 knolo-core 打包一份本地设计或剧本设定集**（做小工具；半天）
   - **第一步**：克隆 https://github.com/HiveForensics-AI/knolo-core，把你常用的配色或剧本设定文档打包并在本地通过 MCP 挂载测试。
3. **围绕「AI 对话隐私与反爬虫」做一期 B 站科普选题**（内容选题；半天）
   - **第一步**：结合 Gemini 聊天标题泄露事件与 HN 热议的屏蔽 Anthropic 爬虫项目，拟定一个「你的 AI 对话到底安不安全」的视频开头。

> 自动核验：出处与数字均能在原始素材中找到

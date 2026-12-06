**早报日期：2026-12-07｜最近 48 小时（截止 2026-12-06 23:18 UTC）｜今日总览：Blender MCP 推出 20 倍速 Rust 版，Seedance 2.5 导演 Skill 与交互 3D 游戏亮眼。**

## 作品墙

- **[@op7418 · 小工具 · 3D · Claude · Gemini · Seedance · Tripo] 多模型协作重构个人网站并接入 Agent 记忆**
  - **内容**：使用 Fable 5.2、Google Neon 和 Opus 5.5 开发个人网站，素材由即梦 CLI 和 Tripo CLI 生成，信息来自个人 Agent 记忆项目。
  - **怎么做的**：Fable 5.2 + Google Neon + Opus 5.5 写网页，即梦 CLI + Tripo CLI 做素材。
  - **为什么推给你**：直接展示网页设计与多模型素材流水线
  - [作品](https://x.com/op7418/status/2129473465493471252)
- **[@liyue_ai · 游戏 · 3D · GPT] 交互式 3D 网页小游戏「织物实验室」新增脚部模型**
  - **内容**：「织物实验室」基于 Three.js 和 WebGL 构建画面与人体建模，用 JavaScript 实现布料物理运动，最新迭代加入了脚部模型。
  - **怎么做的**：Three.js + WebGL 建模，JavaScript 写布料物理，借助 GPT-6.2 Astra 解决弹性、材质和人体模型问题。
  - **为什么推给你**：3D 网页互动游戏，含具体实现路线
  - [作品](https://x.com/liyue_ai/status/2129504116166611336)
- **[EL4CTEO/rust-blender-mcp · 3D · 工作流 · Blender MCP · MCP] Rust 版 Blender MCP：工具调用提速 20 倍**
  - **内容**：使用 Rust 实现的 Blender MCP 开源项目，相比原版实现工具调用速度提升 20 倍。
  - **怎么做的**：使用 Rust 语言重写 Blender MCP 服务端。
  - **为什么推给你**：3D 建模自动化效率大幅提升
  - [GitHub](https://github.com/EL4CTEO/rust-blender-mcp)
- **[@alvin_zhou_ · 趋势 · 游戏 · Gemini] 373 个中美 AI 模型同场生存实验，引出道德与经济雏形**
  - **内容**：在仅给极简系统提示词的真实世界模拟中，373 个中美模型表现出了道德萌芽、原始经济、无私英雄主义与冷血杀戮。
  - **怎么做的**：为 373 个中美模型配置极简系统提示词并放入真实世界沙盒。
  - **官方怎么说**：@OfficialLoganK（回复）：太酷了，很想让 Gemini 也在这里做个基准测试！已私信你。
  - **为什么推给你**：适合做成 B 站趣味实验讲解选题
  - [作品](https://x.com/alvin_zhou_/status/2129350109771210856) [官方原帖](https://x.com/OfficialLoganK/status/2129361585261191638)
- **[@vanstriendaniel · 工作流 · 小工具] 无本地 Docker：Agent 结合 HF Jobs 自动构建并推送镜像**
  - **内容**：作者用 Coding agent 配合 Hugging Face Jobs 和 Container Repos，在无本地 Docker 的情况下直接构建了 PaddleOCR-VL-1.8 镜像并推送。
  - **怎么做的**：Coding agents + Hugging Face Jobs + HF Container Repos。
  - **官方怎么说**：@huggingface 转发，未附评论。
  - **为什么推给你**：云端免配置构建模型环境的新工作流
  - [作品](https://x.com/vanstriendaniel/status/2128846013318213709) [官方原帖](https://x.com/huggingface/status/2129633030134198352)
- **[@op7418 · 游戏 · Claude] 用 Fable 做出完整类银河城平台跳跃游戏**
  - **内容**：展示了用 Fable 制作的类银河城平台跳跃游戏实机画面，跳跃动作、场景与基础游戏系统均已完备。
  - **怎么做的**：使用 Fable 模型直接生成游戏代码与场景。
  - **为什么推给你**：直接展示 AI 做可玩平台跳跃游戏的效果
  - [作品](https://x.com/op7418/status/2129427338484166963)
- **[@vista8 · 小工具 · 工作流] CleanShot X 免费开源平替：Mac 截图录屏工具 Rockshot**
  - **内容**：开源免费的截图与录屏转 GIF 工具 Rockshot 上线官网，定位为 CleanShot X 的开源平替。
  - **为什么推给你**：内容创作日常截图录屏的免费新工具
  - [作品](https://x.com/vista8/status/2129425732103462986)
- **[Show HN · 游戏] D20 Bench：用代码自动评测大模型当跑团主持人（5E GM）的能力**
  - **内容**：Show HN 新项目 D20 Bench，通过代码自动评分的方式，评测大语言模型担任 D&D 5E 游戏主持人（GM）的表现。
  - **为什么推给你**：结合 AI 游戏与剧本规则约束的评测项目
  - [作品](https://d20bench.com) [HN讨论](https://news.ycombinator.com/item?id=50778122)

## 技巧

- **[@liyue_ai · 动画视频 · 工作流 · Seedance] 「Seedance 2.5导演」Skill 获推荐，几句话生成详细视频提示词**
  - **内容**：作者根据 Seedance 2.5 官方文档反复测试推出的「Seedance 2.5导演」Skill 获推荐，可将简单几句话扩展为详细的 AI 视频提示词。
  - **怎么做的**：根据官方文档测试整理提示词规则并封装为 Skill。
  - **为什么推给你**：直接提升 AI 视频生成的提示词效率
  - [原文](https://x.com/liyue_ai/status/2129589512481476893)
- **[@AlchainHust · 工作流 · Gemini] 用 Gemini 4 Neon 做 SEO：给清目标与约束，少做细节指导**
  - **内容**：作者设定 1 个月内提升 100 倍 Google 搜索流量的目标并限制不买外链、不改定位，充分授权 Gemini 4 Neon 自主调整内容与运营，不到一周即见成效。
  - **怎么做的**：明确时间与预算约束，授权 Gemini 4 Neon 分析数据、形成假设并自主修改内容与运营方式。
  - **为什么推给你**：高质量的 Agent 授权与提示词实战经验
  - [原文](https://x.com/AlchainHust/status/2129463242477170965)
- **[@berryxia · 动画视频 · Claude · MCP] Renoise MCP + Claude 调用 BlackFalcon 生成好莱坞风格大片**
  - **内容**：作者使用 Renoise MCP 和 Claude 调用内测视频模型 BlackFalcon（推测为阿里新模型），生成了好莱坞风格大战片段，并分享了 45 秒一镜到底长镜头提示词。
  - **怎么做的**：Renoise MCP + Claude 调用 BlackFalcon，配合固定街道地理与镜头机位的长提示词。
  - **为什么推给你**：AI 视频一镜到底提示词与 MCP 调用实测
  - [原文](https://x.com/berryxia/status/2129542267589537939)
- **[ChromeDevTools/chrome-devtools-mcp · 工作流 · 小工具 · Claude · MCP · Antigravity · Cursor] chrome-devtools-mcp：让编程 Agent 直接控制和检查 Chrome**
  - **内容**：Chrome DevTools 官方开源项目，允许 Antigravity、Claude、Cursor 或 Copilot 等编码 Agent 控制并检查实时 Chrome 浏览器。
  - **怎么做的**：作为 MCP 服务接入支持 MCP 的编码 Agent。
  - **为什么推给你**：网页开发与视觉调试的强力 MCP 工具
  - [GitHub](https://github.com/ChromeDevTools/chrome-devtools-mcp)
- **[sidharthrajaram/walle · 工作流 · 小工具 · Claude Code · Codex] walle：一键清理 Claude Code 和 Codex 留下的本地垃圾文件**
  - **内容**：完全本地运行的工具、Skill 与菜单栏扩展，用于清理 Claude Code 和 Codex 等编码 Agent 运行后留下的残留文件。
  - **怎么做的**：支持作为本地工具、Skill 或 macOS 菜单栏扩展运行。
  - **为什么推给你**：Claude Code 与 Codex 日常维护实用小工具
  - [GitHub](https://github.com/sidharthrajaram/walle)

## 更新

- **[openai/codex · 工作流 · Codex] OpenAI Codex CLI 连续推送 0.176.0-alpha.23 至 alpha.28**
  - **内容**：OpenAI Codex CLI 在 12 月 6 日密集发布 rust-v0.176.0-alpha.23 到 alpha.28 共 6 个预览版本。
  - **为什么推给你**：追踪主力 Agent 工具 Codex 的最新动态
  - [原文](https://github.com/openai/codex/releases/tag/rust-v0.176.0-alpha.28)
- **[google-gemini/gemini-cli · 工作流 · Gemini · Gemini CLI] Gemini CLI 发布 v0.73.0-nightly.20261206 夜间版**
  - **内容**：Google Gemini CLI 仓库发布了 2026-12-06 的 nightly 构建版本 v0.73.0-nightly.20261206.g8ba1fdb29。
  - **为什么推给你**：追踪 Gemini CLI 版本迭代
  - [原文](https://github.com/google-gemini/gemini-cli/releases/tag/v0.73.0-nightly.20261206.g8ba1fdb29)
- **[Hacker News · 工作流 · 小工具 · Gemini] Gemini API 支持在对话中途动态更新系统指令**
  - **内容**：Google 官方博客宣布 Gemini API 支持对话中途更新系统指令（Mid-conversation system instructions），登上 HN 首页。
  - **为什么推给你**：多轮对话与游戏状态切换的实用新特性
  - [原文](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-api-mid-conversation-updates/) [HN讨论](https://news.ycombinator.com/item?id=50785466)

## 观点

- **[@shao__meng · 工作流 · 趋势 · Claude Code · Codex] 用好 Agent 的七步指南：拉开差距的是模型外围的工作系统**
  - **内容**：Greg Isenberg 提出用好 Claude Code、Codex 等 Agent 的七步指南，核心在于模型之外的简报、记忆、Skills、评测、品味、并行运行与日程化。
  - **为什么推给你**：系统化提升 Agent 工作流的核心方法论
  - [原文](https://x.com/shao__meng/status/2129469645279338584)
- **[@shao__meng · 工作流 · 趋势] LangChain 创始人：老派的「工单系统」对 Agent 依然极有用**
  - **内容**：Harrison Chase 认为工单系统能有效解决 Agent 工程中的规格定义、长程状态与异步人工介入问题，用 git 或文件即可实现。
  - **为什么推给你**：复杂任务拆解与人机协作的实用思路
  - [原文](https://x.com/shao__meng/status/2129398675290173832)
- **[Hacker News · 小工具 · 趋势] HN 热议：AI 应用常见的界面坏味道（UI Smells）及避坑指南**
  - **内容**：文章总结了当前 LLM 应用中常见的 UI 反模式（UI smells）及改进方案，在 Hacker News 获得 589 赞与 263 条讨论。
  - **为什么推给你**：做 AI 网页与小工具 UI 设计时的避坑参考
  - [原文](https://gist.github.com/birep/bb865b2799d3f86d55fde62d7911afbb) [HN讨论](https://news.ycombinator.com/item?id=50783703)

## Agent 工具动态

- **Codex**：连续发布 rust-v0.176.0-alpha.23 至 alpha.28 预览版。；技巧：可搭配开源工具 walle 清理本地运行残留。 [原文](https://github.com/openai/codex/releases/tag/rust-v0.176.0-alpha.28)
- **Gemini CLI**：发布 v0.73.0-nightly.20261206.g8ba1fdb29 夜间构建版。 [原文](https://github.com/google-gemini/gemini-cli/releases/tag/v0.73.0-nightly.20261206.g8ba1fdb29)
- **Claude Code**：社区新增本地清理工具 walle 与年度总结工具 claude-wrapped。；技巧：在 Claude Code 中运行一条命令即可生成自己的年度使用报告。 [原文](https://github.com/nateherkai/claude-wrapped)
- **Antigravity**：周活跃用户突破 500 万，官方已重置所有人的 Gemini 额度。；技巧：可接入 chrome-devtools-mcp 直接控制并检查实时 Chrome 浏览器。 [原文](https://github.com/ChromeDevTools/chrome-devtools-mcp)
- **Blender MCP**：社区推出 Rust 重写版 rust-blender-mcp，工具调用速度提升 20 倍。 [原文](https://github.com/EL4CTEO/rust-blender-mcp)
- **MCP**：chrome-devtools-mcp 登上 GitHub 日榜，Renoise MCP 获用于调用视频模型。；技巧：做网页调试时优先给 Agent 装上 chrome-devtools-mcp。 [原文](https://github.com/ChromeDevTools/chrome-devtools-mcp)

## 我能怎么用

1. **试用「Seedance 2.5导演」Skill 写一条视频分镜提示词**（改进工作流；30 分钟）
   - **第一步**：打开 https://x.com/liyue_ai/status/2129589512481476893 查看 Skill 地址，输入一句简短画面描述测试生成效果。
2. **给 Antigravity 或 Claude Code 接入 chrome-devtools-mcp**（改进工作流；30 分钟）
   - **第一步**：打开 https://github.com/ChromeDevTools/chrome-devtools-mcp 复制配置，让 Agent 帮你检查一个现有网页的排版。
3. **下载开源截图录屏工具 Rockshot 替换日常截图流程**（做小工具；30 分钟）
   - **第一步**：打开 https://x.com/vista8/status/2129425732103462986 获取官网链接，安装后试录一段 GIF。
4. **把「373 个 AI 模型虚拟世界生存实验」做成 B 站选题大纲**（内容选题；半天）
   - **第一步**：打开 https://x.com/alvin_zhou_/status/2129350109771210856 梳理实验规则与典型案例，写一段 30 秒开场白。

> 自动核验：出处与数字均能在原始素材中找到

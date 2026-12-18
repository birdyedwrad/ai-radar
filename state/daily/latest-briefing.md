**早报日期：2026-12-19｜最近 48 小时（截止 2026-12-18 23:18 UTC）｜今日总览：Gemini Helium 正式上线并刷屏 3D/游戏作品；Claude Code 与 Antigravity 迎来实用工作流更新。**

## 作品墙

- **[@ai_for_success · 游戏 · Gemini · Antigravity] 3小时做出 60 帧太空站网页游戏 HELIOS STATION**
  - **内容**：作者在 Antigravity 中使用 Gemini Helium 作为并行子智能体，约 3 小时构建出基于 Three.js 的 60FPS 网页游戏。
  - **怎么做的**：在 Antigravity 中调用 Gemini Helium 并行处理任务，输出 Three.js 浏览器端代码。
  - **官方怎么说**：@googledevs（回复）：感谢早期反馈以及与我们一起构建，Ashutosh！🙌
  - **为什么推给你**：3 小时出 60 帧 3D 游戏，非常适合做 B 站实测视频。
  - [作品](https://x.com/ai_for_success/status/2133966732952043903) [官方原帖](https://x.com/googledevs/status/2134055053963284631)
- **[@luccacerf · 游戏 · 3D · Tripo · Gemini] 医院夜班打僵尸版“切水果”游戏**
  - **内容**：作者用 Tripo H 3.5 和 Nano banana 3 配合 Frankstein Agents，制作了一款第三人称医院夜班打僵尸的趣味游戏。
  - **怎么做的**：简短提示词起步，用 Tripo H 3.5 生成 3D 模型、Nano banana 3 辅助，再通过 Agent 组装。
  - **官方怎么说**：@tripoai 转发，未附评论。
  - **为什么推给你**：展示 Tripo 3D 资产直接进游戏项目的完整玩法。
  - [作品](https://x.com/luccacerf/status/2131196313026920475) [官方原帖](https://x.com/tripoai/status/2133882522023117161)
- **[@thtbee_ · 3D · 动画视频 · Gemini] 55 分钟做出会开花的 3D 变形玻璃心**
  - **内容**：作者使用 /swarm 模式全部调度 Gemini Helium，以 250-300 tok/s 的速度迭代 55 分钟，用 three.js 完成 3D 变形玻璃心。
  - **怎么做的**：使用 /swarm 多智能体并发，配合 Gemini Helium 快速迭代 three.js 渲染代码。
  - **官方怎么说**：@googledevs（官方精选）：绽放花朵的 3D 变形玻璃心
  - **为什么推给你**：视觉效果惊艳，适合参考其 3D 网页动效做法。
  - [作品](https://x.com/thtbee_/status/2133983841396396076) [官方原帖](https://x.com/googledevs/status/2134033059976806577)
- **[@auricxofficial · 3D · Gemini] 12 分钟、1.8 美元生成带瀑布的 3D 体素灯塔岛**
  - **内容**：作者用 gemini-helium 耗时 12 分 05 秒，输出 115,435 tokens（成本 1.80 美元），生成了带瀑布的 3D 体素灯塔岛。
  - **怎么做的**：单次长输出调用 gemini-helium，速度达 175.7-191.5 tok/s。
  - **官方怎么说**：@googledevs（官方精选）：带瀑布的 3D 体素灯塔岛
  - **为什么推给你**：成本与耗时数据透明，适合做 3D 生成效率对比。
  - [作品](https://x.com/auricxofficial/status/2133922961237369156) [官方原帖](https://x.com/googledevs/status/2134033058634641709)
- **[@iBrews · 3D · 动画视频 · Tripo] 用 Tripo 批量生成 96 个木偶，在 Vision Pro 演莎士比亚**
  - **内容**：作者结合 Tripo API 与本地大模型，生成包括熊在内的 96 个木偶和道具模型，并在自定义 Unreal Engine 中搬上 Vision Pro。
  - **怎么做的**：通过 Tripo API 批量生成并绑定骨骼动画，由 LLM 编排《冬天的故事》剧本演出。
  - **官方怎么说**：@tripoai 转发，未附评论。
  - **为什么推给你**：3D 资产批量生成+绑定的真实短片制作案例。
  - [作品](https://x.com/iBrews/status/2133629108357648624) [官方原帖](https://x.com/tripoai/status/2133786001449554005)
- **[@claudeai · 3D · 动画视频 · Claude · Claude Code] 艺术家用 Claude Code 写 3D 织物物理模拟**
  - **内容**：艺术家 Boris Acket 在创作 EINDER 系列装置时，使用 Claude Code 构建 3D 模拟以测试织物运动轨迹。
  - **怎么做的**：用 Claude Code 编写 3D 物理模拟脚本。
  - **为什么推给你**：契合你用 AI 工具辅助视觉与动画设计的方向。
  - [作品](https://x.com/claudeai/status/2133949120301912506)
- **[webgpu-kernels/diffusers.js · 动画视频 · 小工具] Diffusers.js：直接在浏览器里生成图片、视频和音乐**
  - **内容**：Hugging Face 热门 Space，利用 WebGPU 在浏览器端直接运行图像、视频与音乐生成模型。
  - **怎么做的**：基于 WebGPU 内核在浏览器静态页面中运行推理。
  - **为什么推给你**：零门槛在线试用，适合做 B 站前端 AI 能力展示。
  - [作品](https://huggingface.co/spaces/webgpu-kernels/diffusers.js)
- **[Product Hunt / Sergii Alekseev · 动画视频 · 小工具] Neural Canvas：AI 边跟你聊天边画画，随时打断改画面**
  - **内容**：Product Hunt 新上榜 AI 产品，支持 AI 在对话过程中实时绘图，并允许用户随时干预后续走向。
  - **为什么推给你**：实时对话+绘图的交互形式很有创意。
  - [作品](https://www.producthunt.com/products/neural-canvas-3)
- **[Product Hunt / Minkyu Lee · 动画视频 · 游戏] ulpaso：用 AI 写歌并支持分轨逐条编辑**
  - **内容**：Product Hunt 热门 AI 音乐工具，支持生成歌曲后按音轨（track by track）进行精细编辑。
  - **为什么推给你**：解决 AI 音乐生成后无法局部修改的痛点。
  - [作品](https://www.producthunt.com/products/ulpaso-2)

## 技巧

- **[@ClaudeDevs · 工作流 · 小工具 · Claude · Claude Code] Claude Code 并行开发时的 3 轮自审技巧**
  - **内容**：DecagonAI 工程师分享工作流：通过一个 Skill 让 Claude 在提交前自动审查自己的改动并修复问题，最多循环 3 轮。
  - **怎么做的**：编写或调用自审 Skill，设定最多 3 轮自动 Review 与 Fix。
  - **为什么推给你**：直接提升 Claude Code 多任务并行时的代码质量。
  - [原文](https://x.com/ClaudeDevs/status/2134051927558324657)
- **[@antigravity · 工作流 · Antigravity] Antigravity 远程体验更新：CLI 可用 /btw 随时插话提问**
  - **内容**：Antigravity 推出 5 项远程更新：侧边栏远程控制会话、语音听写、Web 端实时语音、增强文件查看器，以及 CLI 中的 /btw 旁支提问命令。
  - **怎么做的**：在远程会话的 CLI 中直接输入 /btw 加你的问题即可。
  - **为什么推给你**：非常实用的 Agent 交互细节改进。
  - [原文](https://x.com/antigravity/status/2133725794681725145)
- **[@openclaw · 工作流 · 小工具] OpenClaw 接入 Hugging Face Llama App，支持 Mac 一键跑本地模型**
  - **内容**：OpenClaw 宣布支持 Hugging Face 的 Llama App，用户可通过 GUI 或 CLI 在 Mac 上挑选、下载并直接调用开源模型。
  - **怎么做的**：在 Llama App 中下载适配 Mac 的开源模型，通过 GUI 或 CLI 接入 OpenClaw。
  - **官方怎么说**：@huggingface（回复）：@openclaw @Llama_app 🤗🦞
  - **为什么推给你**：本地开源模型工作流又少了一步折腾。
  - [原文](https://x.com/openclaw/status/2133697106905030806) [官方原帖](https://x.com/huggingface/status/2133850764179120420)

## 更新

- **[anthropics/claude-code · 工作流 · 小工具 · Claude · Claude Code · MCP] Claude Code v2.1.353 发布：MCP 技能正式可用**
  - **内容**：v2.1.353 正式支持来自 MCP 服务器的 Skills；claude -p --output-format json 新增 earlier_results 字段；新增 ctrl+x d 跳过拦截并继续。
  - **为什么推给你**：主力编程工具的重要版本更新。
  - [GitHub](https://github.com/anthropics/claude-code/releases/tag/v2.1.353)
- **[Google Antigravity / Gemini API · 工作流 · 游戏 · Gemini · Antigravity] Gemini Helium 上线 Antigravity 与 API：省 40% 输出且快 2 倍**
  - **内容**：Gemini Helium 在高思考模式下智能度追平 Hydrogen，但输出 tokens 减少超 40%，编程轮次提速最高 2 倍，已在 Antigravity 和 API 免费/付费层全面上线。
  - **为什么推给你**：高频工作流和工具调用的新主力模型。
  - [原文](https://antigravity.google/blog/gemini-helium-in-google-antigravity) [API 日志](https://ai.google.dev/gemini-api/docs/changelog#2026-12-18)
- **[@OpenAIDevs · 小工具 · 工作流 · GPT · Codex] GPT-Live-1.2 支持实时视频输入，已接入 Codex 与 ChatGPT**
  - **内容**：GPT-Live-1.2 支持在语音通话中通过 WebRTC 传入实时视频流，并新增 10 种内置音色，现已用于 ChatGPT 和 Codex 的语音功能。
  - **怎么做的**：在 v1/live/sessions 中将 session.model 设为 gpt-live-1.2 并在 WebRTC 中包含视频。
  - **为什么推给你**：多模态实时交互的新能力，适合做小工具。
  - [原文](https://developers.openai.com/changelog#2026-12-18)
- **[google-gemini/gemini-cli · 工作流 · Gemini · Gemini CLI · MCP] Gemini CLI v0.76.0-nightly：修复 MCP 发现超时**
  - **内容**：v0.76.0-nightly 修复了 MCP 发现错误快速失败与超时分离问题，并确保 Browser Agent 遵循 settings.json 覆盖配置。
  - **为什么推给你**：Gemini CLI 的日常稳定性修复。
  - [GitHub](https://github.com/google-gemini/gemini-cli/releases/tag/v0.76.0-nightly.20261218.gd2cc59adf)

## 观点

- **[@AdamHoltererer · 工作流] Persistent 持久化模式极度消耗额度**
  - **内容**：用户指出 Persistent 模式单次调用并不比 High/xhigh 贵，但它会持续运行不停止，导致一条提示词触发数千次调用。
  - **官方怎么说**：@thsottiaux（回复）：Persistent 就是持久化。微不足道的震惊。
  - **为什么推给你**：实操中极易踩坑的额度消耗提醒。
  - [原文](https://x.com/AdamHoltererer/status/2133996118807835046) [官方原帖](https://x.com/thsottiaux/status/2134015428137558171)
- **[hamel.dev / Hacker News · 趋势] AI 基准测试的谎言（HN 热议 450 赞）**
  - **内容**：文章深入剖析了 AI 基准测试（Benchmarks）中的误导性与局限性，在 HN 获得 450 分与 168 条评论。
  - **为什么推给你**：优质的 B 站内容选题与行业观察视角。
  - [原文](https://hamel.dev/blog/posts/benchmarks/) [HN讨论](https://news.ycombinator.com/item?id=50948647)
- **[Hacker News · 趋势] AI 时代，开源协议（LICENCE）还有意义吗？**
  - **内容**：HN 讨论贴探讨在 AI 大规模抓取数据的背景下，传统开源与内容许可协议在法律与社会层面的实际约束力。
  - **为什么推给你**：高共鸣的社区讨论，适合做趋势了解。
  - [HN讨论](https://news.ycombinator.com/item?id=50954030)

## Agent 工具动态

- **Claude Code**：v2.1.353：MCP 技能正式可用，Projects 存储扩至 50GB，新增 ctrl+x d 跳过拦截。；技巧：并行开发时可配一个自审 Skill，让 Claude 先自己 Review 并修复最多 3 轮再人工看。 [原文](https://github.com/anthropics/claude-code/releases/tag/v2.1.353)
- **Antigravity**：全面接入 Gemini Helium（提速 2 倍、省 40% tokens），并推出 5 项远程交互更新。；技巧：在远程 CLI 会话中运行 /btw，可以不中断正在干活的 Agent 直接提问。 [原文](https://antigravity.google/blog/gemini-helium-in-google-antigravity)
- **Codex**：CLI 密集发布 rust-v0.180.0-alpha.4 至 alpha.9；语音能力升级至 GPT-Live-1.2。 [原文](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.9)
- **Gemini CLI**：v0.76.0-nightly：修复 MCP 发现超时及 Browser Agent 配置覆盖问题。 [原文](https://github.com/google-gemini/gemini-cli/releases/tag/v0.76.0-nightly.20261218.gd2cc59adf)
- **MCP**：Claude 平台测试支持从 MCP 工具直接返回图片（mcp-client-2026-11-21）。 [原文](https://docs.claude.com/en/release-notes/overview#2026-12-18)

## 我能怎么用

1. **在 Antigravity 里用 Gemini Helium 复刻一个 3D 网页小游戏**（内容选题；半天）
   - **第一步**：打开 Antigravity 切换模型为 Gemini Helium，参考 HELIOS STATION 的提示词让它用 Three.js 写一个可玩的 60FPS 太空小游戏，顺便录屏做 B 站实测。
2. **给 Claude Code 加上“3 轮自审”工作流**（改进工作流；30 分钟）
   - **第一步**：点开 @ClaudeDevs 的推文参考做法，对 Claude Code 说：「帮我写一个自审 Skill，每次改完代码后自动 Review 并修复问题，最多循环 3 轮再通知我。」
3. **试用浏览器端免安装多模态工具 Diffusers.js 与 Neural Canvas**（做小工具；30 分钟）
   - **第一步**：在浏览器打开 Diffusers.js 的 HF Space 测试本地生图/视频速度，再去 Product Hunt 体验 Neural Canvas 的边聊边画交互，为下次视觉短片找灵感。
4. **策划一期“为什么 AI 跑分榜越来越不可信”的 B 站视频**（内容选题；半天）
   - **第一步**：阅读 hamel.dev 的《Lies, Damned Lies, and AI Benchmarks》原文，提炼 3 个跑分误区作为视频开头钩子，结合今天 Gemini Helium 实测写一版中文口播脚本。

> 自动核验：出处与数字均能在原始素材中找到

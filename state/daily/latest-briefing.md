**早报日期：2026-12-05｜最近 48 小时（截止 2026-12-04 23:19 UTC）｜今日总览：抖音开放官方 CLI 供 Agent 调用；pixelcore 等像素动画 Skill 和 Claude Code 桌面版更新值得试。**

## 作品墙

- **[@tommy_duval_ · 3D · 动画视频 · Tripo] Vision Pro 掌上街景：球体展开的海岸日落**
  - **内容**：作者在 Apple Vision Pro 上实现将整条海岸街道收纳于掌心，使用 Marble 生成海岸场景，并用 Astra 6.2 制作从微小球体展开并消散的动画，获 12.2 万浏览。
  - **怎么做的**：Marble 生成海岸 3D 场景 + Astra 6.2 制作展开与消散动画。
  - **官方怎么说**：@tripoai（回复）：很高兴看到 Tripo 被这样用于空间计算！
  - **为什么推给你**：3D 场景与动效结合，契合视觉设计与动画兴趣。
  - [作品](https://x.com/tommy_duval_/status/2127699365389275305) [官方原帖](https://x.com/tripoai/status/2128761907742134351)
- **[xikhar/pixelcore · 动画视频 · 游戏 · Claude] pixelcore：零依赖生成浏览器像素游戏与动画**
  - **内容**：开源 Agent Skill，基于纯 WebGL2 着色器、零外部依赖在浏览器中构建实时像素动画和游戏；@kevin_t_ngo 实测用 Claude Fable 5.2 配合该 Skill 纯 JS 生成了像素动画。
  - **怎么做的**：运行 npx skills add xikhar/pixelcore 安装，搭配 Claude Fable 5.2 生成纯 JavaScript 代码。
  - **为什么推给你**：代码生成像素动画，可直接用于 B 站视觉短片。
  - [GitHub](https://github.com/xikhar/pixelcore) [作品](https://x.com/kevin_t_ngo/status/2128693276610097267)
- **[@rameadows · 3D · GPT] 用 ChatGPT Astra 从零设计 3D 打印桌面相机**
  - **内容**：作者基于 ESP32 摄像头模块，让 ChatGPT Astra 根据灵感图设计 3D 可打印桌面相机；主板未到货前先做整体设计，到货后拍照让 Astra 确认细节完成头部结构。
  - **怎么做的**：向 ChatGPT Astra 提供灵感图与需求，分阶段设计并在硬件到货后拍照校准。
  - **官方怎么说**：@OpenAIDevs 转发，未附评论。
  - **为什么推给你**：3D 打印与 AI 结合的硬核创意，适合拓展选题。
  - [作品](https://x.com/rameadows/status/2128697151450726522) [官方原帖](https://x.com/OpenAIDevs/status/2128871029225238701)
- **[@erisiss0 · 游戏 · 小工具 · Hunyuan] 零成本搭建《绝区零》攻略 NotebookLM 知识库**
  - **内容**：作者在 opencode 上调用 Hy4 flash 搭建《绝区零》攻略知识库，单日消耗 3160 万 token、累计约 5370 万 token 且花费为 0 美元，目前为繁体中文版。
  - **怎么做的**：在 @opencode 上使用 Hy4 flash 构建类 NotebookLM 知识库。
  - **官方怎么说**：@TencentHunyuan（回复）：很喜欢你用 Hy4 flash 做的分享，方便发下邮箱或私信我们做个简单回访吗？
  - **为什么推给你**：低成本搭建垂直知识库，适合整理剧本与游戏资料。
  - [作品](https://x.com/erisiss0/status/2127704866307150268) [官方原帖](https://x.com/TencentHunyuan/status/2128785148896596338)
- **[@liyue_ai · 动画视频 · 游戏] MiniMax M4 一句话生成《织物实验室》宣传片**
  - **内容**：作者仅提供《织物实验室》游戏主页链接和一句提示词，MiniMax M4 自行浏览操作并截图二创，生成了动感卡点的 Motion Video，但作者也提到生成速度较慢。
  - **怎么做的**：向 MiniMax M4 提供网页链接与一句话提示词，让其自主浏览截图并制作视频。
  - **为什么推给你**：一句话自动生成网页宣传片，极度契合 B 站内容创作。
  - [作品](https://x.com/liyue_ai/status/2128696215546257655)
- **[HikariDawn/CodecOPSD-H3-Ref2VA · 动画视频] HF Spaces 热门：MiniMax-H3 快速图生视频**
  - **内容**：Hugging Face Spaces 热门应用，基于 MiniMax-H3 Ref2VA，通过参考压缩技术实现极速的参考图转视频生成，已获 50 个点赞。
  - **怎么做的**：基于 Gradio 部署在 Hugging Face Spaces，打开网页即可试用。
  - **为什么推给你**：开箱即用的视频生成 Space，适合动画分镜测试。
  - [作品](https://huggingface.co/spaces/HikariDawn/CodecOPSD-H3-Ref2VA)
- **[Brent Ritchie · 小工具 · 工作流] Loupe：指着 Mac 应用就能让 AI 自动修 Bug**
  - **内容**：Product Hunt 新上架 AI 工具，支持用户直接在 Mac 应用界面上指向需要修改的位置，由 Agent 自动完成修复。
  - **为什么推给你**：所见即所得的界面调试方式，降低改应用门槛。
  - [作品](https://www.producthunt.com/products/loupe-7)
- **[Ankur R · 小工具 · Claude · Codex] Propello：把 Claude/Codex 订阅变成建站工具**
  - **内容**：Product Hunt 新品，将用户现有的 Claude 或 Codex 订阅转化为类似 Lovable 的可视化应用构建器。
  - **为什么推给你**：复用现有 AI 订阅做应用，适合周末快速出原型。
  - [作品](https://www.producthunt.com/products/propello-2)
- **[B站 AI 创造公开赛精选 · 游戏 · 小工具] B站 AI 创造公开赛：在 B 站体验 10 种套娃操作系统**
  - **内容**：B站 AI 创造公开赛官方活动页精选作品，展示在 B 站内运行 10 种不同操作系统并支持互相套娃的创意交互。
  - **为什么推给你**：B 站公开赛精选，具备很强的视频选题借鉴价值。
  - [作品](https://www.bilibili.com/video/BV1H5ytzkEC2)

## 技巧

- **[@vista8 / @op7418 · 工作流 · Gemini] 抖音推出官方 CLI：AI 扫码即可代发视频与回评论**
  - **内容**：抖音开放平台推出官方 CLI，扫码登录后支持投稿、查数据、读回评论、以图搜图，还内置 AI 分身克隆音色回复，输出全为 JSON；@op7418 实测将其接入 Neon 用于账号维护。
  - **怎么做的**：将安装链接发给 Agent 安装，使用抖音扫码登录即可调用。
  - **为什么推给你**：国内头部平台首次官方开放 Agent 接口，实用性极高。
  - [原文](https://x.com/vista8/status/2128710878996652508) [原文](https://x.com/op7418/status/2128709448449610115)
- **[@yankatch / openai/codex · 工作流 · Codex] Codex CLI 新增云端启动命令，持续高频迭代**
  - **内容**：Codex CLI 现已支持云端模式，运行 `codex --cloud` 即可开启新的云端对话；同时 GitHub 仓库在过去 24 小时内连续发布了 0.176.0-alpha.4 至 alpha.13 多个测试版本。
  - **怎么做的**：在终端执行 `codex --cloud`。
  - **官方怎么说**：@OpenAIDevs 转发，未附评论。
  - **为什么推给你**：读者常用工具的新命令，适合长任务场景。
  - [原文](https://x.com/yankatch/status/2128725200699314321) [GitHub](https://github.com/openai/codex/releases/tag/rust-v0.176.0-alpha.13)
- **[@mark_k · 工作流 · GPT] OpenAI Dots 技巧：连上本地电脑调用已登录浏览器**
  - **内容**：默认情况下 OpenAI Dots 使用云端浏览器，但若将其连接到任意一台运行中的本地电脑，Dots 即可访问本地已登录的浏览器会话及本地工具。
  - **怎么做的**：将运行中的本地电脑连接到 OpenAI Dots。
  - **官方怎么说**：@OpenAIDevs 转发，未附评论。
  - **为什么推给你**：打通本地已登录环境的实用技巧。
  - [原文](https://x.com/mark_k/status/2128787737448738907) [官方原帖](https://x.com/OpenAIDevs/status/2128871881822364154)
- **[@hylarucoder · 工作流 · Gemini] 提示词野心测试：直接要求提速 100 倍，Neon 跑出 81 倍**
  - **内容**：受“提示词野心不足”观点启发，有开发者直接向 Gemini Neon 下达“让 xxx 快 100 倍”的指令，Neon 自主运行两小时后将性能最高提升了 81 倍。
  - **怎么做的**：不必解释细节，直接对 Agent 提出“让 xxx 快 100 倍”的极高目标。
  - **为什么推给你**：零门槛就能立刻套用的提示词思路。
  - [原文](https://x.com/hylarucoder/status/2128735363103633777)
- **[@liyue_ai · 动画视频] 先锋暗调电影剪影海报提示词，上传人像直接出图**
  - **内容**：分享了一套适合生成暗调电影剪影艺术海报的中文提示词，强调严格保留上传人像的身份特征与五官比例，结合动态模糊与极简故障艺术风格。
  - **怎么做的**：上传人像图片并粘贴原帖中的中文提示词。
  - **为什么推给你**：直接可用于视觉海报与视频封面制作。
  - [原文](https://x.com/liyue_ai/status/2128648227042009415)

## 更新

- **[@ClaudeDevs · 工作流 · Claude · Claude Code] Claude Code 桌面端大更新：无文件夹也能直接预览页面**
  - **内容**：Claude Code 桌面端支持无文件夹会话预览网页/图片/PDF，Changes 面板支持图片修改前后滑动/高亮对比，可自动起草 CLAUDE.md，且支持快捷键重映射与 /goal 进度卡片。
  - **怎么做的**：更新 Claude Code 桌面应用即可使用，按 Cmd+/ 查看快捷键。
  - **为什么推给你**：高频主力工具的核心体验升级，直接提升设计预览效率。
  - [原文](https://x.com/ClaudeDevs/status/2128934718662172914) [原文](https://x.com/ClaudeDevs/status/2128934725549224160)
- **[anthropics/claude-code · 工作流 · Claude · Claude Code] Claude Code v2.1.337 发布：终端支持一键安装 Git 插件**
  - **内容**：v2.1.337 新增终端命令 `/plugin install <git address>`，支持直接粘贴 git@、https:// 或 owner/repo 安装插件；同时优化了弹窗滚动条、进度条旋转动画及 Markdown 可点击文件路径。
  - **怎么做的**：在终端运行 `/plugin install <git address>`。
  - **为什么推给你**：简化插件安装流程，适合折腾新 Skill。
  - [GitHub](https://github.com/anthropics/claude-code/releases/tag/v2.1.337)
- **[@googledevs / @antigravity · 工作流 · Antigravity] Antigravity 上线多 Agent 并行控制面板**
  - **内容**：Antigravity 推出新 UI，支持在 composer 中快速启动云端或 Git worktree 并行 Agent，侧边栏可调整优先级、实时查看浏览器操作并随时接管光标；另新增 Chrome DevTools 性能诊断功能。
  - **为什么推给你**：读者常用工具之一，多任务并行与网页性能诊断很实用。
  - [原文](https://x.com/googledevs/status/2128897128894447825) [原文](https://x.com/antigravity/status/2128950191965266342)

## 观点

- **[@liyue_ai · 趋势 · Codex] 腾讯 WorkBuddy 与字节抖音 CLI：两种截然不同的 Agent 路线**
  - **内容**：对比腾讯 WorkBuddy 上线屏幕模拟操控微信与抖音开放平台推出官方 CLI，指出腾讯旨在守住入口“往里收”，字节则选择开放接口“往外放”成为被调用的基础设施。
  - **为什么推给你**：看清国内内容平台与 Agent 结合的两种趋势。
  - [原文](https://x.com/liyue_ai/status/2128865394878496940)
- **[@op7418 · 趋势 · 小工具 · Qwen] 16G 内存 Mac 可本地跑 Qwen4-35B-A3B，适合做隐私助手**
  - **内容**：阿里开源 Qwen4-35B-A3B（激活仅 3B），原生支持 1M 上下文与多模态；Unsloth 提供的 GGUF 量化版可在 18G 内存运行，16G 以上 macOS 可本地部署作隐私个人助手。
  - **为什么推给你**：本地多模态长上下文模型，适合处理隐私剧本资料。
  - [原文](https://x.com/op7418/status/2128703535592394812)
- **[Hacker News · 趋势] HN 热议：手写代码与“氛围编程”之间的光谱**
  - **内容**：文章探讨 2026 年在传统手写编码与完全依赖 AI 的“Vibe Coding”之间存在的不同实践光谱，在 HN 获 119 赞与 78 条讨论。
  - **为什么推给你**：适合作为 B 站 AI 编程话题的讨论切入点。
  - [原文](https://dmitryfrank.com/articles/ai_for_coding_in_2026) [HN讨论](https://news.ycombinator.com/item?id=50763084)

## Agent 工具动态

- **Claude Code**：v2.1.337 新增终端 `/plugin install <git address>` 一键装插件；桌面端支持无文件夹预览网页/图片/PDF 及改图前后对比。；技巧：更新桌面端后，直接在 Changes 面板滑动对比 AI 改图前后的像素差异，或按 Cmd+/ 自定义快捷键。 [原文](https://github.com/anthropics/claude-code/releases/tag/v2.1.337)
- **Codex**：连续发布 rust-v0.176.0-alpha.4 至 alpha.13，并正式支持在 CLI 中启动云端会话。；技巧：在终端输入 `codex --cloud` 即可开启云端对话，不占用本地电脑资源。 [原文](https://x.com/yankatch/status/2128725200699314321)
- **Antigravity**：上线多 Agent 并行控制面板，新增 Chrome DevTools 性能诊断与科学文献表格提取。；技巧：在 composer 中同时启动多个并行 Agent，并在侧边栏实时查看浏览器画面、随时接管光标。 [原文](https://x.com/googledevs/status/2128897128894447825)
- **Gemini CLI**：发布 v0.73.0-nightly.20261204.gd2d10b90a 夜间构建版本。 [原文](https://github.com/google-gemini/gemini-cli/releases/tag/v0.73.0-nightly.20261204.gd2d10b90a)

## 我能怎么用

1. **用 pixelcore Skill 做一个像素风 B 站片头或小动画**（内容选题；30 分钟）
   - **第一步**：在终端运行 `npx skills add xikhar/pixelcore`，然后让 Claude Code 用纯 WebGL2 生成一段带灯笼或黑猫元素的像素动画。
2. **给 Agent 装上抖音官方 CLI，测试自动读数据与评论**（改进工作流；30 分钟）
   - **第一步**：打开 @vista8 的推文获取抖音 CLI 安装链接发给你的 Agent，用抖音扫码登录后先试着让它读取近期作品数据与评论。
3. **体验 Claude Code 桌面端无文件夹预览与改图对比**（改进工作流；30 分钟）
   - **第一步**：更新 Claude Code 桌面端，不选任何文件夹直接让它用 ai-design 风格画一张海报，在 Changes 面板滑动对比修改前后的效果。
4. **用“100 倍目标”提示词压榨一次 Agent 的优化极限**（改进工作流；半天）
   - **第一步**：找一个你之前做过的网页动画或小工具，对 Claude Code 或 Gemini 说一句：“把这个页面的加载和动画性能提升 100 倍”。

> 自动核验：出处与数字均能在原始素材中找到

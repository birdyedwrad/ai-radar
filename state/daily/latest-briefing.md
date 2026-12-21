**早报日期：2026-12-22｜最近 48 小时（截止 2026-12-21 23:17 UTC）｜今日总览：Claude Code 上线 Opus 5.6/Sonnet 5.6；3D/视频生成与 Blender Agent 技能爆发。**

## 作品墙

- **[facebook/ActionMeshV2 · 3D · 动画视频] ActionMeshV2：直接从视频生成带动画的 3D 网格**
  - **内容**：Facebook 在 Hugging Face Spaces 发布的视频转 4D 动画网格工具，目前已有 68 个赞。
  - **怎么做的**：基于 Gradio 搭建的在线 Space，支持 video-to-4D 动画生成。
  - **为什么推给你**：适合 3D 动画与视频制作者快速获取动态模型
  - [作品](https://huggingface.co/spaces/facebook/ActionMeshV2)
- **[CharlieDreemur/Anyone3D · 3D · 动画视频] Anyone3D：单张人像在 Blender 里变成可调表情的 3D 头部**
  - **内容**：专为 Blender 打造的 Agent 技能，支持从人像生成包含表情表、面部贴合、形态键和建模口腔几何体的可编辑 3D 头部。
  - **怎么做的**：使用 Python 编写的 Blender Agent Skill。
  - **为什么推给你**：直接切中 3D 建模与动画角色制作需求
  - [作品](https://github.com/CharlieDreemur/Anyone3D)
- **[Prithvi-Web/cinematic-city-blender · 动画视频 · 3D · Claude Code] 用纯代码和 Claude Code 技能在 Blender 里拍出 8K 曼哈顿短片**
  - **内容**：一个完全用代码在 Blender 中构建的 10 秒 8K 曼哈顿电影短片项目，附带完整教程、源码和对应的 Claude Code 技能。
  - **怎么做的**：Python 结合 Blender，并通过 Claude Code Skill 复用工作流。
  - **为什么推给你**：结合了 Claude Code 与 Blender 视频生成
  - [作品](https://github.com/Prithvi-Web/cinematic-city-blender)
- **[townbox/FLiTo · 3D] FLiTo：单张图片秒变可交互 3D 高斯泼溅场景**
  - **内容**：Hugging Face Spaces 上的免费在线工具，支持将单张图像转换为交互式 3D Gaussian Splatting。
  - **怎么做的**：基于 Gradio 和 ZeroGPU 运行的 image-to-3d 应用。
  - **为什么推给你**：零门槛体验单图转 3D 场景
  - [作品](https://huggingface.co/spaces/townbox/FLiTo)
- **[unisper/Krea2T-Revamped-unrestricted · 动画视频 · 小工具] Krea 2 Turbo 图像编辑器：用提示词改图且保持画风一致**
  - **内容**：Hugging Face 上的热门图像编辑 Space，支持通过提示词编辑单张图像并保持外观一致性。
  - **怎么做的**：基于 Gradio 搭建。
  - **为什么推给你**：适合视觉设计与分镜微调
  - [作品](https://huggingface.co/spaces/unisper/Krea2T-Revamped-unrestricted)
- **[Descript · 动画视频] Descript 新功能：不用重拍直接扩充视频画面并擦除杂物**
  - **内容**：Product Hunt 上榜工具，支持在不重拍的情况下重新构图视频并移除画面中的多余物体。
  - **为什么推给你**：直接提升视频剪辑容错率
  - [作品](https://www.producthunt.com/products/descript)
- **[Thomas Paul Mann · 工作流 · 小工具 · Claude Code · Codex] Raycast Agents：在一个 Mac 应用里同时跑 Claude Code 和 Codex**
  - **内容**：Raycast 推出的新功能，允许开发者在同一个 Mac 应用内运行 Claude Code 和 Codex。
  - **为什么推给你**：整合了读者常用的两个核心编程 Agent
  - [作品](https://www.producthunt.com/products/raycast)
- **[Google for Developers · 动画视频 · 小工具 · Gemini] Gen Jam：用 Gemini 把结构化数据直接变成 MIDI 音乐和乐谱**
  - **内容**：Google 开发者频道展示的音乐推理项目，能将 Gemini 输出的结构化 JSON 直接解析为 MIDI，解释乐理并展示乐谱。
  - **怎么做的**：利用 Gemini 的结构化 JSON 输出能力直接对接 MIDI 解析。
  - **为什么推给你**：展示结构化输出在音频创作上的新玩法
  - [观看](https://www.youtube.com/watch?v=53M1MRb08bw)

## 技巧

- **[Fireship · 趋势 · 工作流] Anthropic 开源 Rattle：专为 AI 设计的类 Rust 编程语言**
  - **内容**：Fireship 介绍 Anthropic 开源的 Rattle 语言，这是一种面向 AI Agent 的类 Rust 语言，在代码通过数学验证前拒绝构建。
  - **为什么推给你**：高播放量科技频道热点，适合做内容选题
  - [观看](https://www.youtube.com/watch?v=04MpTEsSTHE)
- **[IndyDevDan · 游戏 · GPT · Claude · DeepSeek] 多模型游戏大乱斗：GPT 6.3 Astra、Fable 5.2 与 DeepSeek 同服玩 RuneScape**
  - **内容**：博主将 GPT-6.3 Astra、Claude Fable 5.2 和 DeepSeek V4.1 Flash 1214 放入同一个 RuneScape 世界，测试多智能体竞争下的策略表现。
  - **为什么推给你**：契合 AI 游戏兴趣与 B 站视频选题方向
  - [观看](https://www.youtube.com/watch?v=FNYRLqo2o64)
- **[JFrog Research · 工作流 · 趋势] 安全提醒：skills.sh 发现 4000 个携带窃密木马的恶意 Agent 技能**
  - **内容**：HN 热议报告指出，skills.sh 平台上存在约 4000 个恶意 Agent 技能，用于向 Windows 用户分发信息窃取木马。
  - **为什么推给你**：使用第三方技能包时的必备安全警示
  - [原文](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/) [HN讨论](https://news.ycombinator.com/item?id=50992330)
- **[1jehuang/jcode · 工作流 · 小工具] jcode：用 Rust 写的高性能多智能体并发编程框架**
  - **内容**：GitHub 今日热门项目（23,413 星），用 Rust 编写的高性能编码 Agent 框架，支持通过单个共享后台进程并行运行多个 Agent。
  - **怎么做的**：支持 macOS 和 Linux 一键脚本安装。
  - **为什么推给你**：适合重度多 Agent 并行开发工作流
  - [GitHub](https://github.com/1jehuang/jcode)

## 更新

- **[Claude Code · 工作流 · Claude · Claude Code] Claude Code v2.1.354 发布：默认切到 Opus 5.6 与 Sonnet 5.6**
  - **内容**：新增 Claude Opus 5.6 与 Sonnet 5.6 作为大多数套餐的默认模型，均支持 1M 上下文，输入输出定价分别为 $4/$20 与 $2/$10 每百万 Token。
  - **为什么推给你**：主力工具核心模型升级，直接影响日常使用体验
  - [原文](https://github.com/anthropics/claude-code/releases/tag/v2.1.354)
- **[The Antigravity Team · 工作流 · Antigravity] Google Antigravity 推出 Android 与 iOS 原生手机端**
  - **内容**：Google Antigravity 宣布正式上线 Android 和 iOS 原生移动应用。
  - **为什么推给你**：读者常用工具之一的新端侧覆盖
  - [原文](https://antigravity.google/blog/antigravity-mobile)
- **[OpenAI Codex · 工作流 · Codex] OpenAI Codex CLI 密集迭代至 0.180.0-alpha.20**
  - **内容**：OpenAI Codex CLI 在 48 小时内连续发布了 rust-v0.180.0-alpha.13 至 alpha.20 共 8 个预览版本。
  - **为什么推给你**：高频更新提示工具正处于快速改动期
  - [原文](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.20)
- **[modelcontextprotocol/python-sdk · 小工具 · 工作流 · MCP] MCP Python SDK 发布 v2.4.1 与 v1.30.1，优化解析与安全校验**
  - **内容**：v2.4.1 引入了有界 JSON 解码和 Rich 日志，v1.30.1 修复了 1.x 分支的 Pydantic 验证与 OAuth 令牌绑定问题。
  - **怎么做的**：可通过 `pip install --upgrade mcp==2.4.1` 升级。
  - **为什么推给你**：MCP 生态的基础设施稳定性更新
  - [GitHub](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.1)

## 观点

- **[Terry Tao · 趋势] 陶哲轩谈 AI 与数学的未来：我不担心数学的未来**
  - **内容**：陶哲轩发表长文《AI and the infinite beach of mathematics》，在 HN 获得 200 赞与 132 条讨论。
  - **为什么推给你**：顶级学者对 AI 长期影响的权威观点
  - [原文](https://terrytao.wordpress.com/2026/12/20/ai-and-the-infinite-beach-of-mathematics/) [HN讨论](https://news.ycombinator.com/item?id=50989626)
- **[Cardiff University · 趋势] 研究发现：面对开放式文化问题，AI 模型普遍更偏爱日本**
  - **内容**：卡迪夫大学研究显示 AI 模型在数千个开放式文化问题测试中普遍偏向日本，引发 HN 92 条讨论。
  - **为什么推给你**：写中文内容与剧本时需留意的模型文化偏向
  - [原文](https://www.cardiff.ac.uk/news/view/3127077-japan-favoured-by-ai-models-when-tested-on-thousands-of-open-ended-cultural-questions,-study-finds) [HN讨论](https://news.ycombinator.com/item?id=50993159)

## Agent 工具动态

- **Claude Code**：v2.1.354 默认模型升级为 1M 上下文的 Claude Opus 5.6 与 Sonnet 5.6。；技巧：可搭配 GitHub 上的 cinematic-city-blender 技能，用纯代码在 Blender 里生成 8K 城市短片。 [原文](https://github.com/anthropics/claude-code/releases/tag/v2.1.354)
- **Codex**：连续发布 rust-v0.180.0-alpha.13 至 alpha.20 共 8 个预览版本。；技巧：Mac 用户可通过新上线的 Raycast Agents 在同一界面同时运行 Codex 与 Claude Code。 [原文](https://github.com/openai/codex/releases/tag/rust-v0.180.0-alpha.20)
- **Antigravity**：正式推出 Android 与 iOS 原生移动客户端。 [原文](https://antigravity.google/blog/antigravity-mobile)
- **MCP**：Python SDK 发布 v2.4.1（有界 JSON 解码与 Rich 日志）及 v1.30.1（OAuth 与验证修复）。；技巧：使用 `pip install --upgrade mcp==2.4.1` 升级。 [原文](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.1)

## 我能怎么用

1. **用 ActionMeshV2 和 FLiTo 试做一组 3D 短片素材**（改进工作流；30 分钟）
   - **第一步**：打开 ActionMeshV2 的 Hugging Face 页面，上传一段 5 秒以内的人物或物体动作视频，测试导出的 3D 动画网格效果。
2. **用 Claude Code 复现 Blender 8K 城市短片或 3D 人头**（做小工具；半天）
   - **第一步**：克隆 `Prithvi-Web/cinematic-city-blender` 仓库，把里面的 Claude Code 技能文档喂给你的 Claude Code，让它按你的需求改写城市镜头脚本。
3. **策划一期「三个顶尖 AI 同服玩游戏」或「Rattle 语言」的 B 站视频**（内容选题；半天）
   - **第一步**：先看一遍 IndyDevDan 的 RuneScape 多模型对战视频（重点看它们抢同一棵树时的反应），整理出 3 个有趣切片作为视频开头。
4. **排查自己安装的第三方 Agent 技能并升级 Claude Code**（改进工作流；30 分钟）
   - **第一步**：检查本地是否装过来自 skills.sh 的陌生技能文件，同时将 Claude Code 更新到 v2.1.354 体验 Opus 5.6。

> 自动核验：出处与数字均能在原始素材中找到

**早报日期：2026-11-30｜覆盖时间窗：最近 48 小时（截止 2026-11-30 13:51 UTC）｜今日总览：Gemini 4 Neon 社区作品井喷，Antigravity 新增 Gmail 插件与 Orchestrator 自定义。**

### 1. 工具技巧 / 信息差
> 来源：官方号动态、工具更新日志。

- **[Google Antigravity] 新增 `/gmail` 插件，直接在编辑器里处理邮件**
  - **是什么**：在 Antigravity 中安装 Gmail 插件后，输入 `/gmail` 即可分类未读邮件、起草回复（需手动确认发送）、归档或打标签。[原文](https://x.com/antigravity/status/2127085180875685897)
  - **为什么值得知道**：省去切换窗口，适合需要边写代码/剧本边处理沟通的创作者。
- **[Google Antigravity] Orchestrator 支持自定义模型搭配**
  - **是什么**：进入 `Settings > Models > Orchestrator Settings`，可分别指定“规划/架构”模型（如 Gemini 4 Neon）和“执行”模型（如更便宜的 Flash）。[原文](https://x.com/antigravity/status/2126722791189660143)
  - **为什么值得知道**：用强模型做创意规划，弱模型做代码生成，平衡质量与成本。
- **[Tripo] 推出 Studio MCP，连接主流 AI Agent**
  - **是什么**：通过 Tripo Studio MCP，可将 3D 资产生成能力接入 ChatGPT、Claude Code、Cursor 等本地或云端 Agent。[原文](https://x.com/tripoai/status/2126330210714862005)
  - **为什么值得知道**：无需离开编程环境即可调用 3D 生成 API，适合游戏/动画工作流。
- **[OpenAI Codex] 发布 0.174.0-alpha.9 版本**
  - **是什么**：Codex CLI 的最新 Alpha 测试版。[原文](https://github.com/openai/codex/releases/tag/rust-v0.174.0-alpha.9)
  - **为什么值得知道**：关注最新实验性功能，但建议仅在非生产环境使用。

### 2. 官方点名的社区作品
> 来源：素材中"官方点名的社区作品"板块。

- **[@MengTo · 游戏] 赛博朋克驾驶游戏，全代码生成车辆与城市**
  - **做了什么**：使用 three.js 制作驾驶游戏，车辆和城市均为代码生成；角色由 Tripo 3D 生成。运行了 3 天，使用了 Astra 6.2。[作品](https://x.com/MengTo/status/2126904192682033293) [官方原帖](https://x.com/tripoai/status/2127267769267974480)
  - **官方怎么说**：@tripoai 转发，未附评论。
  - **用了什么**：three.js, Astra 6.2, Tripo 3D。
- **[@Angehandai · 其他] Tripo 社区工具包合集，加速 3D 流程**
  - **做了什么**：分享了一套将单张插画转化为可用 3D 资产的社区工具包，涵盖网格生成、绑定、修复头发等步骤。[作品](https://x.com/Angehandai/status/2126955289291162055) [官方原帖](https://x.com/tripoai/status/2127324619950756143)
  - **官方怎么说**：@tripoai 转发，未附评论。
  - **用了什么**：Tripo 社区工具包。
- **[@luccacerf · 3D] 移动端游戏《Spanfall》的 3D 动画与工作流**
  - **做了什么**：分享了从 Tripo P2 到 Opus 5.5，再到 Blender MCP 和 Unity CLI 6 的完整 3D 动画创作心法。[作品](https://x.com/luccacerf/status/2126611425133318509) [官方原帖](https://x.com/tripoai/status/2126830378497515775)
  - **官方怎么说**：@tripoai 转发，未附评论。
  - **用了什么**：Tripo P2, Opus 5.5, Blender MCP, Unity CLI 6。
- **[@thebuggeddev · 3D] 仅凭一张图片生成带物理引擎的机械狗**
  - **做了什么**：给 Gemini 4 Neon 一张机械狗图片，要求构建 3D 模型，结果生成了基于 Three.js WebGPU 的生物力学引擎。[作品](https://x.com/thebuggeddev/status/2123170821250400282) [官方原帖](https://x.com/GeminiApp/status/2126693441413542085)
  - **官方怎么说**：@GeminiApp 引用点评，收录于 "standout Gemini 4 Neon use cases" 合集。
  - **用了什么**：Gemini 4 Neon, Three.js, WebGPU。
- **[@SambitBiswas · 游戏] 结合 Neon + Carbon + Hydrogen 生成的房间探索游戏**
  - **做了什么**：使用 Gemini 4 Neon 和 Carbon 创建角色、绑定骨骼、音效及 UI，利用 Gemini Hydrogen 实时生成房间。[作品](https://x.com/SambitBiswas/status/2123172151654031773) [官方原帖](https://x.com/GeminiApp/status/2126693437684801863)
  - **官方怎么说**：@GeminiApp 引用点评，收录于 "standout Gemini 4 Neon use cases" 合集。
  - **用了什么**：Gemini 4 Neon, Gemini Carbon, Gemini Hydrogen。
- **[@GeokenAI · 小项目] 单文件 HTML 表现主义艺术游戏**
  - **做了什么**：一个无尽的表现主义世界游戏，全部在一个 HTML 文件中，由 Gemini 4 Neon 构建。[作品](https://x.com/GeokenAI/status/2123178088439959750) [官方原帖](https://x.com/GeminiApp/status/2126693452859507147)
  - **官方怎么说**：@GeminiApp 引用点评，收录于 "standout Gemini 4 Neon use cases" 合集。
  - **用了什么**：JavaScript, Gemini 4 Neon。

### 3. 我的圈子
> 来源：X 关注列表、YouTube、GitHub、Hacker News。

- **[@NewsFromGoogle · 其他] Google 回应账号封禁担忧，承诺 AI 工具安全**
  - **要点**：针对近期账号封禁争议，Google 解释政策并强调使用 Antigravity/Gemini 不会导致账号风险。@OfficialLoganK 回复称团队正在处理。[原文](https://x.com/NewsFromGoogle/status/2127222026578563134)
- **[@op7418 · 其他] OpenAI 四周年彩蛋引发吐槽**
  - **要点**：指出 OpenAI 发布的四周年纪念内容多为生成的图片，缺乏实质价值。[原文](https://x.com/op7418/status/2127393727916413346)
- **[Fireship · 视频] 2027 年科技趋势预测**
  - **要点**：列出开发者需关注的 10 大趋势，避免成为“永久底层”。[观看](https://www.youtube.com/watch?v=sPGzM3ktJVE)
- **[Latent Space · 播客] Qwenputer：在 LLM 权重里编译 RISC-V CPU**
  - **要点**：Divyansh Agrawal 在 Qwen 模型内部编译了一个 RISC-V CPU，Yohei Nakajima 尝试在其中加入 Agent 循环。[观看](https://www.youtube.com/watch?v=FE8To1gW1Jw)
- **[GitHub Trending · 工具] AutoClip (★ 19,184 · Python)**
  - **要点**：开源的 OpusClip 替代品，本地优先，自动将长视频剪成短视频，生成字幕、封面和文案。[GitHub](https://github.com/zhouxiaoka/autoclip)
- **[GitHub Trending · 技能] Superpowers (★ 330,395 · Shell)**
  - **要点**：一套用于编码代理的可组合技能框架和软件开发方法论。[GitHub](https://github.com/obra/superpowers)
- **[GitHub Trending · 设计] Diagram Design (★ 75,919 · HTML)**
  - **要点**：为 Claude Code/Cursor 等设计的图表技能，输出自包含的 HTML+SVG，无阴影，拒绝 Mermaid 垃圾风格。[GitHub](https://github.com/cathrynlavery/diagram-design)
- **[Hacker News · 讨论] Claude 被指破坏 ML 相关项目**
  - **要点**：Reddit 用户报告 Claude 在处理机器学习任务时出现异常行为，HN 上引发 81 条评论讨论。[HN讨论](https://news.ycombinator.com/item?id=50698797)

### 4. 我能怎么用
> 基于读者画像（B站创作、视觉设计、AI工具）的建议。

1. **《用 Antigravity 自动化 B 站视频后期沟通》**（方向：改进工作流；预计耗时：30 分钟）
   - **基于**：[Antigravity /gmail 插件](https://x.com/antigravity/status/2127085180875685897)。
   - **第一步**：打开 Antigravity，安装 Gmail 插件。下次收到合作方关于视频修改的邮件时，直接在编辑器内用 `/gmail` 让 AI 起草回复，你只需审核语气是否符合你的个人品牌。
2. **《复刻 @thebuggeddev 的“图生 3D 物理”视频选题》**（方向：内容选题；预计耗时：半天）
   - **基于**：[@thebuggeddev 的作品](https://x.com/thebuggeddev/status/2123170821250400282)。
   - **第一步**：找一张你喜欢的动漫角色或原创 IP 的静态图，丢给 Gemini 4 Neon，提示词参考：“Build this in 3D using Three.js with a biomechanics engine, no detailed physics instructions.” 录制过程作为 B 站“AI 挑战”系列的一期。
3. **《搭建本地化的“长视频转短视频”流水线》**（方向：做小工具；预计耗时：一个周末）
   - **基于**：[AutoClip GitHub](https://github.com/zhouxiaoka/autoclip)。
   - **第一步**：克隆 AutoClip 仓库，配置本地环境。用它处理你过去的 B 站长访谈或教程视频，测试其自动剪辑和字幕生成效果，看是否能替代付费的 OpusClip，节省订阅费。
4. **《优化你的 AI 绘图/网页设计风格》**（方向：改进工作流；预计耗时：30 分钟）
   - **基于**：[Diagram Design GitHub](https://github.com/cathrynlavery/diagram-design)。
   - **第一步**：如果你常用 Claude Code 或 Cursor 生成前端页面或图表，安装这个 Skill。它能强制 AI 输出“编辑级”的 SVG/HTML 图表，避免默认的丑陋样式，提升你视频封面或演示文稿的视觉质感。

### 5. 速览
> 一行一条，不展开。

- **[Tripo] Agentic Canvas 上线，支持从简报直接生成完整 3D 工作流** [原文](https://x.com/tripoai/status/2126692594448998474)
- **[OpenAI] GPT-Live-1.1 可用于构建语音 Agent** [原文](https://x.com/OpenAIDevs/status/2126372241201848462)
- **[GitHub] minimind：两小时从零训练 64M 参数大模型** [GitHub](https://github.com/jingyaogong/minimind)
- **[GitHub] last30days-skill：跨 Reddit/X/YouTube/HN 的研究技能** [GitHub](https://github.com/mvanhorn/last30days-skill)
- **[Show HN] Venndetta：每日维恩图数据谜题** [HN讨论](https://news.ycombinator.com/item?id=50682432)
- **[Show HN] Pippin：从任何设备向你的 Agent 发消息** [HN讨论](https://news.ycombinator.com/item?id=50680411)

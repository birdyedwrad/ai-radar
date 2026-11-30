**早报日期：2026-11-30｜覆盖时间窗：最近 48 小时（截止 2026-11-30 14:19 UTC）｜今日总览：Antigravity 原生插件生态爆发，Tripo MCP 接入工作流，Gemini Neon 视觉生成实测。**

### 1. 工具技巧 / 信息差
> 来源：官方号动态、官方更新日志。

- **[Google Antigravity · GitHub PR 内联引用] 聊天框直接贴 PR 链接即可悬浮查看状态与评论**
  - **是什么**：在 Antigravity 聊天中粘贴 GitHub PR 链接，会自动生成 Inline PR pills，鼠标悬停可查看分支、状态和评论，Overview 菜单可查看所有关联 PR。
  - **为什么值得知道**：无需切换浏览器窗口，直接在 AI 编程环境中追踪代码审查进度，提升开发效率。[原文](https://x.com/antigravity/status/2126360403022069908)
- **[Tripo Studio · MCP 服务器上线] 让 Claude Code / Cursor 等 Agent 直接调用 3D 生成能力**
  - **是什么**：Tripo 推出 Studio MCP，支持将 3D 模型生成、修复、纹理烘焙等能力接入 ChatGPT、Claude、Cursor 等 AI Agent。
  - **为什么值得知道**：打通了“文本/图像 -> 3D 资产”的自动化链路，适合做游戏原型或动画素材的快速迭代。[原文](https://x.com/tripoai/status/2126330210714862005)
- **[OpenAI Codex · GPT-Live-1.1 语音代理] 官方演示如何构建带实时语音交互的电商客服**
  - **是什么**：OpenAI 开发者展示利用 GPT-Live-1.1 读取运费、Decisions API 评估退货损坏、WebMCP 调用购物车工具的完整语音代理案例。
  - **为什么值得知道**：展示了多模态 Agent 在实际业务场景中的组合用法，对做智能客服或语音助手有参考价值。[原文](https://x.com/OpenAIDevs/status/2126372238853112227)
- **[Google Developers · Agent Retrieval 托管摄取] 一次 API 调用完成文件导入与带引用的搜索**
  - **是什么**：Vertex AI 引入 Managed Ingestion 和 SearchDocuments，开发者可直接从 Cloud Storage 导入文档/视频，通过单次 API 调用获取带页码和时间戳的引用答案。
  - **为什么值得知道**：简化了 RAG（检索增强生成）流程，无需自建复杂的分块和嵌入管道。[原文](https://developers.googleblog.com/from-files-to-cited-answers-in-one-api-call-managed-ingestion-and-searchdocuments-in-agent-retrieval/)

### 2. 官方点名的社区作品
> 来源：素材中"官方点名的社区作品"板块。

- **[@MengTo · 游戏] 用 Tripo 生成角色，结合 Three.js 打造赛博朋克驾驶游戏**
  - **做了什么**：作者使用 Astra 6.2 运行 3 天，通过 Tripo 3D 生成唯一的 3D 角色模型，其余车辆和城市均为代码生成，实现了逼真的驾驶体验。
  - **官方怎么说**：@tripoai 转发，未附评论。
  - **用了什么**：Astra 6.2, Tripo 3D, Three.js。[作品](https://x.com/MengTo/status/2126904192682033293) [官方原帖](https://x.com/tripoai/status/2127267769267974480)
- **[@shaunralston · 小项目] 用 GPT-6.2 Astra 在 Codex 中构建复古 Mac 风格计算器**
  - **做了什么**：为 ModRetro 卡带开发了 'Chromatic OS'，包含一个 160×144 像素的微型桌面，具备可保存笔记的记事本和计算器功能。
  - **官方怎么说**：@OpenAIDevs 转发，未附评论。
  - **用了什么**：GPT-6.2 Astra, Codex。[作品](https://x.com/shaunralston/status/2127206245895696437) [官方原帖](https://x.com/OpenAIDevs/status/2127405355957403866)
- **[@luccacerf · 3D] 分享 3D 动画与美术工作流：Tripo P2 -> Opus 5.5 -> Blender MCP -> Unity CLI 6**
  - **做了什么**：作者公开了其移动游戏《Spanfall》的开发管线，展示了如何利用上述工具链高效产出 3D 动画和艺术资源。
  - **官方怎么说**：@tripoai 转发，未附评论。
  - **用了什么**：Tripo P2, Opus 5.5, Blender MCP, Unity CLI 6。[作品](https://x.com/luccacerf/status/2126611425133318509) [官方原帖](https://x.com/tripoai/status/2126830378497515775)
- **[@Angehandai · 其他] 整理 Tripo 社区工具包，解决网格组装与绑定痛点**
  - **做了什么**：指出 Tripo 社区已打包大量工具，可将单张插画转化为 Agent 可执行的 3D 资产生成套件，减少手动修模和绑定的时间。
  - **官方怎么说**：@tripoai 转发，未附评论。
  - **用了什么**：Tripo Community Toolkits。[作品](https://x.com/Angehandai/status/2126955289291162055) [官方原帖](https://x.com/tripoai/status/2127324619950756143)
- **[@crtvTeknologist · 其他] 使用 Gemini Neon 辅助制作弹珠台 UI 套装**
  - **做了什么**：展示了由 Gemini Neon 协助生成的 Pinball UI 界面集合，并附带音效演示。
  - **官方怎么说**：@GeminiApp 引用点评，作为 "standout Gemini 4 Neon use cases" 合集的一部分。
  - **用了什么**：Gemini Neon。[作品](https://x.com/crtvTeknologist/status/2123420978709488058) [官方原帖](https://x.com/GeminiApp/status/2126693455107596552)
- **[@Octoberry · 动画] 用 Gemini Neon 生成宇宙太阳与螺旋星系动画**
  - **做了什么**：作者表示该模型效率极高，单次尝试耗时约 30 分钟，仅消耗 5 小时限额的 7%，效果令人印象深刻。
  - **官方怎么说**：@GeminiApp 引用点评，作为 "standout Gemini 4 Neon use cases" 合集的一部分。
  - **用了什么**：Gemini Neon。[作品](https://x.com/Octoberry/status/2123414212320047558) [官方原帖](https://x.com/GeminiApp/status/2126693457875870168)

### 3. 我的圈子
> 来源：X 关注列表、GitHub Trending。

- **[@vista8 · 工具] 将常用 Obsidian 插件改造为 Antigravity 原生插件**
  - **要点**：开源了 4 个插件，包括「乔木 UI 学习」（13561 套参考+62 组件词典）、「乔木封面设计」、「乔木 AI RSS」等，可直接在 Antigravity 侧边栏使用。[原文](https://x.com/vista8/status/2127306217454481643)
- **[@vista8 · 趋势] 模型智力评测新视角：游戏《血染钟楼》**
  - **要点**：指出玩《血染钟楼》最强的 AI 模型并非 Fable 5.2，而是 GPT-6.2 Astra；且 Opus 4.6 在某些表现上优于更新的 4.7/4.8。[原文](https://x.com/vista8/status/2126993670377546055)
- **[@vista8 · 小项目] 一站式播客录制工作台 Podbay 内测**
  - **要点**：耗时一天开发，支持 AI 跟读提词、多音轨录音、自动 Shownotes 生成及封面设计。目前限 200 人内测。[原文](https://x.com/vista8/status/2127019376243335298)
- **[zhouxiaoka/autoclip · 工具] 开源 AI 视频剪辑工具 AutoClip**
  - **要点**：★ 19,205 · Python。本地优先的 OpusClip 替代品，一键将长视频剪成适配抖音/TikTok/YouTube Shorts 的短视频，含字幕、封面和文案。[原文](https://github.com/zhouxiaoka/autoclip)
- **[mvanhorn/last30days-skill · 工具] AI Agent 技能：全网话题调研**
  - **要点**：★ 77,937 · Python。跨 Reddit, X, YouTube, HN 等平台研究任意主题并生成综合摘要的技能。[原文](https://github.com/mvanhorn/last30days-skill)
- **[cathrynlavery/diagram-design · 工具] 编辑级图表设计 Skill**
  - **要点**：★ 75,936 · HTML。为 Claude Code/Codex 等提供 52 种图表类型，输出自包含 HTML+SVG，无阴影无 Mermaid 杂乱感。[原文](https://github.com/cathrynlavery/diagram-design)
- **[google-labs-code/stitch-skills · 工具] Stitch Design Skills 库**
  - **要点**：★ 14,693 · TypeScript。专为 Stitch MCP 服务器设计的 Agent Skills，兼容 Antigravity, Gemini CLI, Claude Code 等。[原文](https://github.com/google-labs-code/stitch-skills)
- **[sol1560/Captae · 工具] 本地媒体下载器与库**
  - **要点**：★ 1,482 · Rust。支持 macOS/Windows/Linux，带浏览器扩展和 MCP 服务器，供 AI 助手调用。[原文](https://github.com/sol1560/Captae)

### 4. 我能怎么用
> 基于读者画像（B站创作、剧本、视觉设计、AI工具）。

1. **《搭建“图文转 3D”快速原型工作流》**（方向：改进工作流；预计耗时：半天）
   - **基于**：[@MengTo · 游戏] 和 [@luccacerf · 3D] 的 Tripo 工作流，以及 [Tripo Studio · MCP 服务器上线]。
   - **第一步**：安装 Tripo Studio MCP，配置到 Claude Code 或 Antigravity 中。尝试输入一段简单的角色描述或上传一张概念图，让 Agent 调用 Tripo 生成基础 Mesh，测试是否能直接导出用于 Blender 或游戏引擎。
2. **《利用 Antigravity 插件优化 B 站选题与封面设计》**（方向：内容选题 / 视觉设计；预计耗时：30 分钟）
   - **基于**：[@vista8 · 工具] 的「乔木 UI 学习」和「乔木封面设计」插件。
   - **第一步**：访问 Vista8 提供的 GitHub 链接，安装这两个 Antigravity 插件。在写脚本时，用「乔木 UI 学习」快速查找竞品视频的界面布局灵感；在设计封面时，用「乔木封面设计」套用模板并调整比例，直接生成符合平台要求的封面草图。
3. **《测试 Gemini Neon 在抽象视觉动画中的表现》**（方向：了解趋势 / 内容选题；预计耗时：1 小时）
   - **基于**：[@Octoberry · 动画] 和 [@crtvTeknologist · 其他] 的 Gemini Neon 用例。
   - **第一步**：打开 Google AI Studio 或 Antigravity，选择 Gemini 4 Neon 模型。尝试输入类似“宇宙太阳与螺旋星系”或“复古弹珠台 UI”的提示词，观察其生成速度和细节质量，看是否适合用于制作 B 站视频的片头或背景循环动画。
4. **《部署 AutoClip 实现长视频自动切片》**（方向：改进工作流；预计耗时：一个周末）
   - **基于**：[zhouxiaoka/autoclip · 工具]。
   - **第一步**：克隆 AutoClip 仓库，按照 README 在本地部署。导入你过去的一期长访谈或教程视频，测试其自动识别高光片段、生成字幕和适配竖屏封面的效果，评估是否能替代现有的手动剪辑流程。

### 5. 速览
> 一行一条，不展开。

- **[OpenAI Codex · 版本] Release 0.174.0-alpha.9** [原文](https://github.com/openai/codex/releases/tag/rust-v0.174.0-alpha.9)
- **[Google Antigravity · 博客] Bringing MCP Apps to Antigravity** [原文](https://antigravity.google/blog/mcp-apps-in-antigravity)
- **[Google Antigravity · 博客] Expanding the Antigravity Plugin Ecosystem** [原文](https://antigravity.google/blog/plugin-ecosystem-momentum)
- **[OpenAI 开发者 · Changelog] Nov 24 Update chat-latest (GPT-6.2 family)** [原文](https://developers.openai.com/changelog#2026-11-24)
- **[Google Developers · 安全] Securing AI agents against intent hijacking with Semantic governance policies** [原文](https://developers.googleblog.com/did-the-user-ask-for-this-securing-ai-agents-against-intent-hijacking-with-semantic-governance-policies/)
- **[GitHub Trending · 工具] obra/superpowers ★ 330,416 · Shell** [原文](https://github.com/obra/superpowers)
- **[GitHub Trending · 工具] firecrawl/firecrawl ★ 213,443 · TypeScript** [原文](https://github.com/firecrawl/firecrawl)
- **[GitHub Trending · 工具] elementalsouls/Claude-BugHunter ★ 29,543 · Python** [原文](https://github.com/elementalsouls/Claude-BugHunter)

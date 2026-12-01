**早报日期：2026-11-30｜最近 24 小时（截止 2026-12-01 04:13 UTC）｜今日总览：Tripo 与 Codex/Blender MCP 打通 3D 工作流；Antigravity 原生支持 Gmail 插件。**

## 作品墙

- **[@MengTo · 游戏 · 3D · GPT · Codex] 全代码生成的赛博朋克驾驶游戏**
  - **内容**：作者使用 three.js 制作赛博朋克驾驶游戏，利用 GPT-6.2 Astra 跑了 3 天生成代码，并用 Tripo 生成了唯一的 3D 角色模型。
  - **怎么做的**：使用 three.js 构建基础框架，通过 Codex/Astra 生成车辆和城市代码，用 Tripo 导出角色模型并导入。
  - **官方怎么说**：@tripoai 转发，未附评论。
  - **为什么推给你**：展示了前端代码生成结合 AI 3D 资产的完整工作流。
  - [作品](https://x.com/MengTo/status/2126904192682033293) [官方原帖](https://x.com/tripoai/status/2127267769267974480)
- **[@tripoai · 3D · 动画视频 · Codex · MCP · Blender MCP] 一张图自动生成完整 3D 场景**
  - **内容**：演示了 Codex 如何调度 Tripo Studio MCP 生成贴图 3D 资产，再用 Blender MCP 进行组装和多视角检查。
  - **怎么做的**：Codex 作为主控 Agent，调用 Tripo Studio MCP 生成模型，再调用 Blender MCP 在软件内摆放和渲染。
  - **为什么推给你**：打通了从图像到 3D 场景的自动化管线。
  - [作品](https://x.com/tripoai/status/2127417373447831842)
- **[@shaunralston · 小工具 · GPT · Codex] 运行在卡带上的迷你复古系统**
  - **内容**：作者用 GPT-6.2 Astra 和 Codex 为 ModRetro 卡带做了一个 Chromatic OS，包含 160x144 像素的桌面环境。
  - **怎么做的**：使用 Codex 编写底层驱动和 UI 逻辑，适配极低的分辨率限制。
  - **官方怎么说**：@OpenAIDevs 转发，未附评论。
  - **为什么推给你**：展示了 AI 在受限硬件上做创意小工具的潜力。
  - [作品](https://x.com/shaunralston/status/2127206245895696437) [官方原帖](https://x.com/OpenAIDevs/status/2127405355957403866)
- **[TapTap 制造 · 游戏] 《键落之时》等 TapTap 精选 AI 游戏**
  - **内容**：包括《键落之时》、《越跳越有钱》等多款由 TapTap 制造平台生成的 AI 游戏合集。
  - **怎么做的**：使用 TapTap 制造的 AI 游戏生成工具链。
  - **为什么推给你**：国内最直接的 AI 游戏试玩入口。
  - [作品](https://www.taptap.cn/app/913365) [作品](https://www.taptap.cn/app/876002)
- **[Product Hunt · 小工具] Parallel AI for Google Ads**
  - **内容**：Stop burning ad spend. Audit, build & run campaigns safely Discussion | Link
  - [作品](https://www.producthunt.com/products/parallel-4)
- **[官方点名的社区作品 · 小工具] @balakhonoff: 1/ I spent the whole weekend experimenting wit**
  - **内容**：1/ I spent the whole weekend experimenting with GPT-6.2 Astra and the @LeRobotHF SO-101 robot arm. Honestly, I’m impressed by how precise its movements can be w
  - [作品](https://x.com/balakhonoff/status/2127153043569254471)
- **[官方点名的社区作品 · 小工具] @Angehandai: the Tripo community has been quietly shipping a**
  - **内容**：the Tripo community has been quietly shipping a goldmine of toolkits. you generate a mesh in minutes, then spend days assembling parts, fixing hair, rigging, an
  - [作品](https://x.com/Angehandai/status/2126955289291162055)
- **[官方点名的社区作品 · 小工具] @nearbycoder: @OfficialLoganK @raulvk @_mohansolo @rodydavis**
  - **内容**：@OfficialLoganK @raulvk @_mohansolo @rodydavis Seems pretty broken tbh... https://t.co/kWNBkyQUOE 官方点名: @OfficialLoganK（回复） · 官方原话: @nearbycoder @raulvk @_mohan
  - [作品](https://x.com/nearbycoder/status/2127249341618544984)

## 技巧

- **[@antigravity · 工作流 · Antigravity] Antigravity 新增 Gmail 插件**
  - **内容**：Antigravity 推出 /gmail 斜杠命令，可在插件市场安装，支持阅读、草拟和归档邮件。
  - **怎么做的**：在 Antigravity 插件市场搜索 Gmail 并安装，然后在对话框输入 /gmail。
  - **为什么推给你**：显著提升了日常沟通效率。
  - [原文](https://x.com/antigravity/status/2127085180875685897)
- **[@vista8 · 工作流 · 小工具 · Antigravity] 将 Obsidian 插件移植到 Antigravity**
  - **内容**：作者开源了乔木 UI 学习、封面设计等 4 个 Antigravity 原生插件，实现了在编辑器内浏览参考图和 RSS。
  - **怎么做的**：使用 agy plugin install 命令安装 GitHub 上的开源插件仓库。
  - **为什么推给你**：提供了定制 AI 编辑器界面的新思路。
  - [原文](https://x.com/vista8/status/2127306217454481643)

## 更新

- **[@xiaohu · 工作流 · Claude Code · Cursor · MCP] NotebookLM 开放 API 与 MCP**
  - **内容**：Google NotebookLM 正式提供 API 和 MCP 接口，支持批量上传链接、PDF 等，并可被外部 Agent 调用。
  - **怎么做的**：配置 NotebookLM 的 MCP 服务地址，在 Claude Code 或 Cursor 中添加该服务器。
  - **为什么推给你**：打通了个人知识库与 AI 编程环境的壁垒。
  - [原文](https://x.com/xiaohu/status/2127244721009590355)
- **[@xiaohu · 工作流] TRAE 宝：云端通宵跑任务**
  - **内容**：TRAE 发布个人助理功能，提供云端电脑，支持关机后任务继续执行及手机端交互。
  - **怎么做的**：下载 TRAE 客户端，开通会员体验云端助理功能。
  - **为什么推给你**：解决了本地算力不足和断网中断的问题。
  - [原文](https://x.com/xiaohu/status/2127297664098484705)

## 观点

- **[@dotey · 趋势] AI 时代品味比技能更重要**
  - **内容**：指出随着模型升级，很多操作技巧会变成默认功能，但审美和判断力无法被替代。
  - **为什么推给你**：对创作者的核心竞争力有深刻洞察。
  - [原文](https://x.com/dotey/status/2127279709046141327)
- **[@shao__meng · 趋势] 长程 Agent 仍卡在状态一致性**
  - **内容**：引用 a16z 合伙人观点，指出通用长程 Agent 面临上下文腐烂、Skills 覆盖不全和优先级排序难题。
  - **为什么推给你**：客观评估了当前 Agent 技术的边界。
  - [原文](https://x.com/shao__meng/status/2127185914489397308)

## Agent 工具动态

- **Antigravity**：新增 /gmail 插件支持，以及第三方插件生态扩展。；技巧：尝试安装社区开发的 UI 参考或 RSS 插件，将其变为全能工作台。 [原文](https://x.com/antigravity/status/2127085180875685897)
- **Codex**：增强了对 MCP 协议的编排能力，可串联多个专业工具。；技巧：利用 Codex 同时调用 Tripo 和 Blender MCP，实现从 2D 图到 3D 场景的自动化。 [原文](https://x.com/tripoai/status/2127417373447831842)
- **Claude Code**：可通过 MCP 无缝连接 NotebookLM 知识库。；技巧：配置 NotebookLM MCP，让 Claude Code 基于你的专属资料库回答问题和创作。 [原文](https://x.com/xiaohu/status/2127244721009590355)

## 我能怎么用

1. **测试 Antigravity 的邮件处理能力**（改进工作流；30 分钟）
   - **第一步**：打开 Antigravity，在插件市场搜索并安装 Gmail 插件，尝试用 /gmail 指令整理未读邮件。
2. **搭建 NotebookLM + Claude Code 知识库**（改进工作流；半天）
   - **第一步**：查阅 NotebookLM API/MCP 文档，配置 Claude Code 的 mcp.json，将你的剧本素材库接入。
3. **体验 Tripo 到 Blender 的自动化流程**（了解趋势；一个周末）
   - **第一步**：观看 @tripoai 发布的教程视频，尝试用 Codex 配合 Tripo Studio MCP 生成一个简单的 3D 道具。

> 自动核验：出处与数字均能在原始素材中找到

**早报日期：2026-11-30｜最近 24 小时（截止 2026-12-01 04:13 UTC）｜今日总览：Tripo 与 Codex/Blender MCP 联动工作流发布，NotebookLM API/MCP 上线。**

## 作品墙

- **[@MengTo · 游戏 · 3D · GPT] 全代码生成的赛博朋克驾驶游戏**
  - **内容**：车辆和城市完全由代码生成，仅角色使用 Tripo 3D 生成，跑了 3 天完成。
  - **怎么做的**：使用 Astra 6.2 配合三个 skills 进行开发，角色模型通过 Tripo 3D 生成。
  - **官方怎么说**：@tripoai 转发，未附评论。
  - **为什么推给你**：AI 辅助独立游戏开发的完整技术栈展示
  - [作品](https://x.com/MengTo/status/2126904192682033293) [官方原帖](https://x.com/tripoai/status/2127267769267974480)
- **[@shaunralston · 小工具 · 趋势 · GPT · Codex] ModRetro 上的迷你复古桌面系统**
  - **内容**：在实体卡带上运行 1984 Mac 风格的微型桌面，含计算器和记事本。
  - **怎么做的**：使用 GPT-6.2 Astra 在 Codex 中构建 Chromatic OS。
  - **官方怎么说**：@OpenAIDevs 转发，未附评论。
  - **为什么推给你**：AI 编程结合实体硬件的极客小项目
  - [作品](https://x.com/shaunralston/status/2127206245895696437) [官方原帖](https://x.com/OpenAIDevs/status/2127405355957403866)
- **[@tripoai · 3D · 工作流 · Codex · MCP · Blender MCP] 一键生成完整 Blender 场景的工作流**
  - **内容**：一张图和一句提示词，自动生成 8 个带贴图的 3D 资产并组装成场景。
  - **怎么做的**：Codex 负责编排，调用 Tripo Studio MCP 生成资产，再用 Blender MCP 组装和多视角检查。
  - **为什么推给你**：直接提升 3D 场景搭建效率的 Agent 工作流
  - [作品](https://x.com/tripoai/status/2127417373447831842)
- **[@kevin_t_ngo · 动画视频 · Seedance] 基于 Seedance 2.5 的流畅动画短片**
  - **内容**：受 antrofrog 启发制作的动画，展示了最新的视频生成能力。
  - **怎么做的**：通过 fal workflows 调用 Seedance 2.5 模型生成。
  - **为什么推给你**：了解当前顶级视频模型的生成上限
  - [作品](https://x.com/kevin_t_ngo/status/2127324316278878552)
- **[TapTap 制造 · 游戏] TapTap 制造：键落之时**
  - **内容**：TapTap 官方精选的 AI 生成游戏，网页端可直接试玩。
  - **怎么做的**：使用 TapTap 制造平台生成。
  - **为什么推给你**：国内最易上手的 AI 游戏创作平台案例
  - [作品](https://www.taptap.cn/app/913365)
- **[TapTap 制造 · 游戏] TapTap 制造：越跳越有钱**
  - **内容**：TapTap 官方精选的休闲 AI 游戏，验证了快速出 Demo 的能力。
  - **怎么做的**：使用 TapTap 制造平台生成。
  - **为什么推给你**：适合寻找轻量级互动内容的灵感
  - [作品](https://www.taptap.cn/app/876002)
- **[Product Hunt · 小工具] Parallel AI for Google Ads**
  - **内容**：Stop burning ad spend. Audit, build & run campaigns safely Discussion | Link
  - [作品](https://www.producthunt.com/products/parallel-4)
- **[官方点名的社区作品 · 小工具] @balakhonoff: 1/ I spent the whole weekend experimenting wit**
  - **内容**：1/ I spent the whole weekend experimenting with GPT-6.2 Astra and the @LeRobotHF SO-101 robot arm. Honestly, I’m impressed by how precise its movements can be w
  - [作品](https://x.com/balakhonoff/status/2127153043569254471)

## 技巧

- **[@dotey · 工作流] GitHub PR/Issue 的 AI 自动化处理流程**
  - **内容**：总结了一套让 AI 评估、对比方案并决定合并或重写的 4 步 Prompt 流程。
  - **怎么做的**：先分析 Issue 价值，再让 AI 给出自己的方案，最后对比 PR 质量决定 A/B/C 三种处理方式。
  - **为什么推给你**：开源维护者或独立开发者必备的效率技巧
  - [原文](https://x.com/dotey/status/2127192584267395428)

## 更新

- **[@xiaohu · 工作流 · 小工具 · MCP · Claude Code · Cursor] Google NotebookLM 正式开放 API 与 MCP**
  - **内容**：知识库终于能作为“外挂大脑”接入 Claude Code、Cursor 等 AI 助手。
  - **怎么做的**：通过新开放的接口，Agent 可以自动批量喂入文档，并在开发环境中直接检索背景知识。
  - **为什么推给你**：打通个人知识库与日常开发环境的壁垒
  - [原文](https://x.com/xiaohu/status/2127244721009590355)
- **[@shao__meng · 工作流 · 小工具 · Claude Code · MCP] Anthropic 开源 sentry-autofix 错误自动修复**
  - **内容**：Sentry 出现新报错时，Agent 会自动读取堆栈、复现问题并提交最小修复 PR。
  - **怎么做的**：利用 Managed Agents 会话，通过 Sentry MCP 服务读取数据并挂载仓库进行修复。
  - **为什么推给你**：极具实用价值的自动化运维/调试工作流
  - [原文](https://x.com/shao__meng/status/2127252019870367805)
- **[@antigravity · 工作流 · Gemini · Antigravity] Antigravity 推出 /gmail 插件与机器人工作台**
  - **内容**：可在 Antigravity 内直接处理邮件；同时推出针对 Gemini 4 Hydrogen 的 Robotics 插件。
  - **怎么做的**：输入 /gmail 即可分类未读邮件并起草回复，需显式批准发送。
  - **为什么推给你**：将日常沟通整合进 AI IDE 的新思路
  - [原文](https://x.com/antigravity/status/2127085180875685897)

## 观点

- **[@dotey · 趋势] AI 技能易被替代，品味才是护城河**
  - **内容**：很多 AI 技巧只是在给不成熟的模型打补丁，模型升级后就会失效，但审美不会。
  - **为什么推给你**：对内容创作者核心竞争力的深刻洞察
  - [原文](https://x.com/dotey/status/2127279709046141327)
- **[@shao__meng · 趋势] 长程 Agent 仍面临状态一致性与上下文腐烂难题**
  - **内容**：a16z 合伙人指出，通用长程 Agent 离投产还远，主要卡在跨系统状态同步和上下文管理。
  - **为什么推给你**：了解当前 Agent 技术的真实瓶颈
  - [原文](https://x.com/shao__meng/status/2127185914489397308)

## Agent 工具动态

- **Codex**：深度集成多模态与 MCP 生态，可作为中枢编排其他工具。；技巧：尝试让 Codex 串联 Tripo Studio MCP 和 Blender MCP 完成复杂的 3D 资产流水线。 [原文](https://x.com/tripoai/status/2127417373447831842)
- **Antigravity**：插件市场扩展，新增 /gmail 邮件处理和 Robotics 机器人开发支持。；技巧：安装歸藏设计插件或乔木 UI 学习插件，将设计资源和灵感库直接接入侧边栏。 [原文](https://x.com/op7418/status/2127274510093336732)
- **Claude Code**：可通过 MCP 协议连接外部知识库（如 NotebookLM）和监控工具（如 Sentry）。；技巧：配置 NotebookLM MCP，让 Claude Code 在写代码时自动引用你的个人文档背景。 [原文](https://x.com/xiaohu/status/2127244721009590355)

## 我能怎么用

1. **测试 Tripo + Blender MCP 的 3D 场景生成工作流**（改进工作流；半天）
   - **第一步**：打开 @tripoai 的原帖链接，查看具体的 setup 和 prompt，准备一张参考图尝试跑通流程。
2. **将个人知识库接入 Claude Code / Cursor**（改进工作流；30 分钟）
   - **第一步**：阅读 xiaohu 关于 NotebookLM API/MCP 的推文，获取配置提示词，将其添加到你的 AI IDE 设置中。
3. **优化 GitHub PR 审查流程**（做小工具 / Skill；30 分钟）
   - **第一步**：复制 dotey 分享的 4 步 Prompt 模板，下次遇到开源项目的 PR 时丢给 AI 让它按步骤评估。
4. **体验 TapTap 制造的 AI 游戏生成能力**（内容选题；一个周末）
   - **第一步**：访问 TapTap 制造页面，挑选《键落之时》或《越跳越有钱》试玩，思考能否用类似逻辑做一个 B 站互动视频的小 Demo。

> 自动核验：出处与数字均能在原始素材中找到

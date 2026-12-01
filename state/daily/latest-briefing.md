**早报日期：2026-12-01｜最近 48 小时（截止 2026-12-01 04:43 UTC）｜今日总览：Codex Cloud 支持浏览器测试，Claude Code 推出 Projects 并行任务。**

## 作品墙

- **[@tripoai · 3D · 工作流 · Codex · MCP · Blender MCP] Codex 调度 Tripo 和 Blender 生成完整 3D 场景**
  - **内容**：通过一张参考图和提示词，利用 Codex 编排 Tripo Studio MCP 生成 8 个带纹理的 3D 资产，并用 Blender MCP 自动组装成完整场景。
  - **怎么做的**：使用 Codex 作为主控，调用 Tripo Studio MCP 进行 3D 资产生成，随后调用 Blender MCP 进行多视角检查和场景组装。
  - **为什么推给你**：展示了 AI Agent 自动化 3D 资产生产线的潜力
  - [作品](https://x.com/tripoai/status/2127417373447831842)
- **[@balakhonoff · 趋势 · GPT] 用 GPT-6.2 Astra 控制 SO-101 机械臂完成复杂动作**
  - **内容**：开发者利用 GPT-6.2 Astra 结合 LeRobot HF SO-101 机械臂，通过试错学习实现了高精度的物理操作。
  - **怎么做的**：将 GPT-6.2 Astra 接入机器人控制回路，让模型通过视觉反馈和试错来优化机械臂的运动轨迹。
  - **官方怎么说**：@OpenAIDevs 转发，未附评论。
  - **为什么推给你**：AI 在具身智能领域的最新应用案例
  - [作品](https://x.com/balakhonoff/status/2127153043569254471)
- **[@kevin_t_ngo · 游戏 · 小工具 · Claude · MCP] 一天内用 Fable 5.2 和 fal MCP 做出像素风银河恶魔城**
  - **内容**：开发者使用 Fable 5.2 和 fal MCP，在没有游戏引擎的情况下，纯靠 JavaScript 程序化生成并实时渲染了一个像素风游戏。
  - **怎么做的**：利用 Fable 5.2 生成核心逻辑，通过 fal MCP 处理资源或渲染指令，直接在浏览器中运行。
  - **为什么推给你**：展示了纯代码生成游戏的极致效率
  - [作品](https://x.com/kevin_t_ngo/status/2127446377525637433)
- **[@kevin_t_ngo · 动画视频 · 小工具 · Claude] Claude 用 JavaScript 逐帧绘制的蚂蚁与西瓜短片**
  - **内容**：一个关于蚂蚁和西瓜的短篇故事，每一帧画面都是由 Claude 编写的 JavaScript 代码直接绘制生成的。
  - **怎么做的**：指示 Claude 编写复杂的 Canvas 绘图函数，通过代码逻辑而非图像素材来呈现动画效果。
  - **为什么推给你**：适合 B 站创作者探索代码生成动画的新形式
  - [作品](https://x.com/kevin_t_ngo/status/2127440116461535391)
- **[TapTap 制造 · 游戏] TapTap 制造精选：《键落之时》等 AI 游戏可试玩**
  - **内容**：TapTap 制造平台推出了多款由 AI 辅助开发的精选游戏，包括《键落之时》、《越跳越有钱》等，支持网页直接试玩。
  - **怎么做的**：使用 TapTap 制造的 AI 工具链进行游戏逻辑和美术资源的快速迭代。
  - **为什么推给你**：国内 AI 游戏创作平台的最新成果展示
  - [作品](https://www.taptap.cn/app/913365) [作品](https://www.taptap.cn/app/876002)
- **[Hugging Face Spaces · 小工具] Kandinsky ImageSR 2.0：一步式图像超分与增强**
  - **内容**：kandinskylab 推出的新 Space，提供基于 Kandinsky 架构的一步式图像增强和超分辨率服务。
  - **怎么做的**：上传低清图片，模型通过单步扩散过程直接输出高清增强版。
  - **为什么推给你**：实用的图像处理小工具，可用于素材修复
  - [作品](https://huggingface.co/spaces/kandinskylab/Kandinsky-ImageSR-2.0-Demo)
- **[Product Hunt · 小工具] Parallel AI for Google Ads**
  - **内容**：Stop burning ad spend. Audit, build & run campaigns safely Discussion | Link
  - [作品](https://www.producthunt.com/products/parallel-4)
- **[官方点名的社区作品 · 小工具] @TribooVast:  Tripo Xmas Challenge is officially LIVE! Bring**
  - **内容**：Tripo Xmas Challenge is officially LIVE! Bring your Christmas characters to life, unleash your 3D creativity, and celebrate with creators around the world! $1,0
  - [作品](https://x.com/TribooVast/status/2127617434287018329)

## 技巧

- **[@GoogleAIStudio · 工作流 · Gemini] Google AI Studio 重构文档以适配 Coding Agents**
  - **内容**：Google 宣布 Gemini API 文档已迁移至 AI Studio，并针对 AI 编程助手进行了优化，提供 llms.txt 和 Markdown 格式。
  - **怎么做的**：开发者可以让自己的 Agent 直接读取这些为机器优化的文档页面，降低 Token 消耗并提高准确性。
  - **为什么推给你**：提升 Agent 查阅文档效率的最佳实践
  - [原文](https://x.com/GoogleAIStudio/status/2127481942493037009)

## 更新

- **[@ClaudeDevs · 工作流 · Claude · Claude Code] Claude Code 推出 Projects 功能，支持并行任务协调**
  - **内容**：Claude Code 的 Projects 功能进入 Beta，允许用户在一个持续对话中分配大型任务，Claude 会自动将其拆分为多个线程并行执行。
  - **怎么做的**：在组织设置中开启 Project coordinator，即可创建项目并让 Claude 协调子任务。
  - **为什么推给你**：极大提升复杂项目的开发管理效率
  - [原文](https://x.com/ClaudeDevs/status/2127508383783903626)
- **[@OpenAIDevs · 工作流 · GPT · Codex] Codex Cloud 新增浏览器与桌面环境支持**
  - **内容**：Codex Cloud 现在允许用户在云端环境中直接使用浏览器和桌面应用，用于构建、测试功能或复现 Bug。
  - **怎么做的**：在 Plus/Pro/Business 计划中，选择 Work in -> Cloud -> Default environment，即可启动带有 GUI 的云端实例。
  - **为什么推给你**：解决了云端 Agent 无法进行可视化测试的痛点
  - [原文](https://x.com/OpenAIDevs/status/2127535412822659537)
- **[@ClaudeDevs · 工作流 · Claude · Claude Code] Anthropic 发布 Claude Security 插件 GitHub Action**
  - **内容**：Claude Code 的安全插件现已支持作为 GitHub Action 运行，可自动审查 Pull Request 中的漏洞并建议修复方案。
  - **怎么做的**：安装 /plugin install claude-security@claude-plugins-official，并在 CI/CD 流程中配置该 Action。
  - **为什么推给你**：自动化代码安全审计的新利器
  - [原文](https://x.com/ClaudeDevs/status/2127487260300079139)

## 观点

- **[@dotey · 趋势] 牛津公布 2026 年度词 slopaganda：AI 批量生产的宣传垃圾**
  - **内容**：牛津大学出版社将 slopaganda 定为年度词，指代利用生成式 AI 制作并在社交媒体大范围传播的低质量宣传内容。
  - **怎么做的**：该词结合了 slop（AI 垃圾内容）和 propaganda（宣传），反映了当前互联网信息环境的恶化趋势。
  - **为什么推给你**：提醒创作者注意内容质量与真实性
  - [原文](https://x.com/dotey/status/2127577199528354261)
- **[@dotey · 趋势 · Claude] Anthropic 主动推迟旗舰模型训练以加强安全**
  - **内容**：Anthropic CEO Dario Amodei 发文称，公司决定将下一代旗舰模型的预训练推迟至少 6 周，并将核心研发人员调岗至安全工作。
  - **怎么做的**：此举旨在响应“Pace the Frontier”倡议，通过自我减速来确保 AI 发展的安全性与控制权。
  - **为什么推给你**：前沿实验室对 AI 安全态度的重要风向标
  - [原文](https://x.com/dotey/status/2127478248405696984)

## Agent 工具动态

- **Claude Code**：v2.1.333 及 Projects Beta：新增 REVIEW.md 支持；Projects 功能允许并行协调多线程任务。；技巧：尝试使用 Projects 功能将一个大型重构任务拆解，观察 Claude 如何自动分发子任务。 [原文](https://github.com/anthropics/claude-code/releases/tag/v2.1.333)
- **Codex**：Cloud 版本重大更新：支持 SSH 连接、OIDC 短期凭证、以及内置浏览器/桌面环境用于测试。；技巧：利用新的 Default environment，无需本地配置即可在云端运行需要 GUI 交互的 Web 应用测试。 [原文](https://x.com/OpenAIDevs/status/2127535424994415031)
- **Antigravity**：服务条款更新：明确允许被其他 AI 编程工具（如 Claude Code）作为子智能体或工具调用。；技巧：可以在 herdr 或其他框架中集成 Antigravity CLI，利用其无头模式执行自动化脚本。 [原文](https://x.com/dotey/status/2127614521762074895)

## 我能怎么用

1. **体验 Codex Cloud 的浏览器测试能力**（改进工作流；30 分钟）
   - **第一步**：登录 OpenAI 账号，进入 Codex Cloud，创建一个 Default environment 的任务，尝试让它打开一个网页并截图。
2. **调研 TapTap 制造的 AI 游戏案例**（内容选题；半天）
   - **第一步**：访问 TapTap 制造精选页面，试玩《键落之时》，分析其关卡设计和美术风格是如何通过 AI 工具实现的。
3. **配置 Claude Code Projects 进行并行开发**（改进工作流；一个周末）
   - **第一步**：在 Claude Code 的组织设置中开启 Project coordinator，选择一个正在进行的中型项目，尝试用 Projects 功能管理其子任务。

> 自动核验：出处与数字均能在原始素材中找到

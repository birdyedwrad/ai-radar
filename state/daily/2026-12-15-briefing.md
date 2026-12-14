**早报日期：2026-12-15｜最近 48 小时（截止 2026-12-14 23:17 UTC）｜今日总览：GPT-6.3 Astra 霸榜 3D 与游戏作品墙，OpenAI 推出实时控屏工具 Skydive。**

## 作品墙

- **[@basakzsy · 游戏 · 3D · GPT] 用 GPT-6.3 Astra 打造“活体城镇”3D 游戏**
  - **内容**：作者用 GPT-6.3 Astra 在虚幻引擎中开发了一款整个城镇都是活体有机体的游戏，获得了近 37 万次浏览。
  - **怎么做的**：使用 fal 生成网格、贴图和语音，在 Blender 中完成绑定，最终在 Unreal Engine 中用 GPT-6.3 Astra 驱动逻辑。
  - **官方怎么说**：@OpenAIDevs 转发，未附评论。
  - **为什么推给你**：高互动官推转发的 AI 游戏管线案例
  - [作品](https://x.com/basakzsy/status/2132285742458028227) [官方原帖](https://x.com/OpenAIDevs/status/2132588913688707208)
- **[@krishnerkar · 3D · 动画视频 · GPT] 单条提示词 3D 还原圣家堂 144 年建造延时**
  - **内容**：作者向 GPT-6.3 Astra 输入一条提示词，模型耗时 20 小时检索历史档案、蓝图与卫星图，最终重建出圣家堂 144 年建造史的 3D 延时大片，获百万浏览。
  - **怎么做的**：单条提示词驱动 GPT-6.3 Astra 自主检索历史图像与卫星数据并完成 3D 建模。
  - **官方怎么说**：@OpenAIDevs 转发，未附评论。
  - **为什么推给你**：百万播放的 AI 3D 历史视觉大片
  - [作品](https://x.com/krishnerkar/status/2131877531280347304) [官方原帖](https://x.com/OpenAIDevs/status/2132462540651139583)
- **[@axbehr · 动画视频 · GPT · Codex] 在 Codex 中用 GPT-6.3 Astra 制作科幻短片**
  - **内容**：作者一直想拍科幻电影，于是测试在 Codex 中极限压榨 GPT-6.3 Astra 的能力，最终产出了完整的科幻短片并分享了经验。
  - **怎么做的**：在 Codex 中调用 GPT-6.3 Astra 制作。
  - **官方怎么说**：@OpenAIDevs 转发，未附评论。
  - **为什么推给你**：Codex + Astra 制作短片的实战参考
  - [作品](https://x.com/axbehr/status/2132285441022018044) [官方原帖](https://x.com/OpenAIDevs/status/2132519389677396377)
- **[@tripoai · 动画视频 · 3D · Tripo] Tripo 演示纯代码驱动的 38 秒路径追踪动画**
  - **内容**：Tripo 官方展示了纯代码生成视频的管线，全程零手动点击界面，100% 由 JSON 驱动动画，帧级精确可控。
  - **怎么做的**：Tripo H3.5 Preview 生成 24 个定制模型，6 阶段 Headless Blender 脚本处理 UV 与材质，Playwright 将 Three.js 录制为 JSON 驱动 Cycles 渲染。
  - **为什么推给你**：绝对可控的 3D 动画生成新思路
  - [原文](https://x.com/tripoai/status/2132475702670663895)
- **[heygen-com/hyperframes · 动画视频 · 小工具 · Claude Code · Codex] HeyGen 开源 Hyperframes：写 HTML 就能渲染成 MP4 视频**
  - **内容**：HeyGen 开源的 AI 视频编辑器（10.4 万星），支持用 Claude Code、Codex 或免费 Studio 应用编辑素材、编写 HTML 并渲染为 MP4。
  - **怎么做的**：通过编写 HTML 描述画面与动画，由 Hyperframes 引擎渲染导出 MP4。
  - **为什么推给你**：直接赋能代码视频与动画制作
  - [GitHub](https://github.com/heygen-com/hyperframes)
- **[cayden970207/nb3-pixel-character-craft · 游戏 · 小工具 · Gemini] 开源 2D 像素游戏角色生成技能包**
  - **内容**：开源的 Nano Banana 3 Agent Skill，内置 12 种工作室风格预设与 CC0 骨骼人偶，支持无损网格提取和自动镜像拼合图集。
  - **怎么做的**：基于 Nano Banana 3 的 Agent Skill，结合 8 方向等距与 4 方向俯视人偶模板生成。
  - **为什么推给你**：像素游戏开发的现成素材利器
  - [GitHub](https://github.com/cayden970207/nb3-pixel-character-craft)
- **[rjwittams/earshot · 小工具] Earshot：本地 GPU 运行的语音转文字应用**
  - **内容**：Hugging Face 热门 Space，支持在用户本地设备的 GPU 上直接运行语音转文字。
  - **为什么推给你**：开箱即用的本地语音转写工具
  - [作品](https://huggingface.co/spaces/rjwittams/earshot)
- **[Mariz Melo · 小工具 · 工作流] Enio：在本地替你操作电脑的 AI 助手**
  - **内容**：登上 Product Hunt 的本地 AI Agent 应用，能够在用户的电脑上直接执行各类操作任务。
  - **为什么推给你**：Product Hunt 每日新上架 AI 应用
  - [作品](https://www.producthunt.com/products/enio)

## 技巧

- **[gnawbit/tabretake · 动画视频 · 小工具 · Claude Code · Codex] TabRetake：用一句话让 AI 自动重录产品演示视频**
  - **内容**：Show HN 新项目 TabRetake，通过 Playwright 和 FFmpeg 从 JSON 自动录制网页应用演示，支持直接用 Codex 或 Claude Code 一句话修改并重录。
  - **怎么做的**：编辑 JSON 脚本或向 Codex / Claude Code 下达指令，驱动 Playwright 自动操作并由 FFmpeg 录制。
  - **为什么推给你**：极省时间的软件演示视频自动化工具
  - [GitHub](https://github.com/gnawbit/tabretake) [HN讨论](https://news.ycombinator.com/item?id=50890206)

## 更新

- **[@OpenAIDevs · 工作流 · 趋势 · Codex] OpenAI 发布 Skydive：实时视频流控屏，速度提升 10 倍**
  - **内容**：OpenAI 在 macOS 版 ChatGPT 与 Codex 桌面端推出 Skydive（Pro 与 Business Premium 用户可用），跳过截图步骤直接接入实时视频流，操作速度比以往快 10 倍以上。
  - **怎么做的**：通过实时视频流接入模型进行推理，用户可随时用语音或文字插话调整方向。
  - **为什么推给你**：今天最重磅的电脑操作 Agent 更新
  - [原文](https://x.com/OpenAIDevs/status/2132559140262416852) [HN讨论](https://news.ycombinator.com/item?id=50895017)
- **[@GeminiApp · 工作流 · 趋势 · Gemini] Google 推出新版 Gemini Agent：一条长对话管所有杂事**
  - **内容**：Google 发布新版 Gemini Agent，支持单条连续对话、iMessage 集成与主动简报提醒，目前面向美、加、澳、韩免费开放；Gemini Live 挂断后也能继续后台干活。
  - **为什么推给你**：个人日常 Agent 交互形态的新变化
  - [原文](https://x.com/GeminiApp/status/2132521556450701476) [HN讨论](https://news.ycombinator.com/item?id=50893169)
- **[@ClaudeDevs · 工作流 · Claude · Claude Code] Claude Code v2.1.347：后台自动压缩上下文 + 审查测试**
  - **内容**：Claude Code 本地会话默认开启后台自动压缩（可在 /config 关闭）；v2.1.347 新增 /eval-builder 测试 /code-review 效果，并在自动模式拦截操作时给出快捷放行提示（ctrl+x y）。
  - **为什么推给你**：直接提升 Claude Code 日常使用流畅度
  - [原文](https://x.com/ClaudeDevs/status/2132513194094846332) [GitHub](https://github.com/anthropics/claude-code/releases/tag/v2.1.347)
- **[@Kling_ai · 动画视频 · Kling · MCP] Kling 4.5 预览版发布：单次直出 45 秒视频 + 草稿模式**
  - **内容**：Kling 4.5 Preview 上线网页端，支持 3–45 秒单次成片、16,000 tokens 长剧本输入、18 种语言配音、480p 草稿模式（$0.014/秒）以及原生 MCP 和 CLI 支持。
  - **为什么推给你**：视频生成时长与成本控制大幅进化
  - [原文](https://x.com/Kling_ai/status/2132520998549307525) [原文](https://x.com/berryxia/status/2132519904096244149)
- **[Google Antigravity · 工作流 · Gemini · Antigravity] Google Antigravity v2.39.0：支持对话分支与自带 Key**
  - **内容**：Antigravity 发布 v2.39.0，支持分叉对话（Fork conversations）及自带 Gemini API Key，同时官方推出了冬季雪天主题。
  - **为什么推给你**：读者主力工具之一的实用功能更新
  - [原文](https://www.producthunt.com/products/google-antigravity) [原文](https://x.com/googledevs/status/2132566425483235503)
- **[@deepseek_ai · 3D · 工作流 · DeepSeek] DeepSeek-V4.1-Flash-1214 开源：新增后台控屏与 3D 重建**
  - **内容**：DeepSeek 发布并开源 V4.1-Flash-1214，官网与 API 已同步更新且价格不变；支持并行工具调用、长程后台操作电脑，并能根据视频参考在 3D 中重建复杂动态场景。
  - **为什么推给你**：开源高性价比模型的 Agent 与 3D 能力跃升
  - [原文](https://x.com/deepseek_ai/status/2132452693746864478) [HN讨论](https://news.ycombinator.com/item?id=50889013)

## 观点

- **[@dotey · 趋势] 宝玉：别用 AI 10 倍制造垃圾，要用 AI 打磨 10 倍精品**
  - **内容**：宝玉分享观点称，2027 年做产品需要的是一流的做工、出色的设计和十足的用心，而不是用 AI 10 倍速制造垃圾内容。
  - **为什么推给你**：对内容创作者与独立开发者的清醒提醒
  - [原文](https://x.com/dotey/status/2132576486272172511)
- **[@oran_ge · 动画视频 · 趋势 · Kling · GPT] 对比 Kling 4.5 与 Astra：同质化模板 vs 百花齐放**
  - **内容**：Orange 评论称，相比 GPT-6.3 Astra 作品的百花齐放，Kling 4.5 预热案例全是一个模板和画风，观众在正式发布前就已经看吐了。
  - **为什么推给你**：帮助判断不同视频/视觉模型的风格上限
  - [原文](https://x.com/oran_ge/status/2132613737375060204)
- **[@hylarucoder · 趋势] 开发者吐槽：AI 编程让我把 Vim 快捷键忘得只剩 JK**
  - **内容**：开发者调侃“AI 编程害人不浅”，一年前熟练使用 Vim HJKL 各种快捷键，现在技能退化到只记得 JK。
  - **为什么推给你**：社区对 AI 编程依赖度的真实写照
  - [原文](https://x.com/hylarucoder/status/2132546327326367922)

## Agent 工具动态

- **Claude Code**：v2.1.347：本地会话默认开启后台自动压缩上下文，新增 /eval-builder 测试代码审查效果。；技巧：当自动模式拦截了终端命令时，按 ctrl+x y 可设置为永久放行。 [原文](https://github.com/anthropics/claude-code/releases/tag/v2.1.347)
- **Codex**：macOS 桌面端上线 Skydive 实时视频流控屏（Pro/Business 可用），CLI 持续高频迭代至 rust-v0.180.0-alpha.1。；技巧：用 Skydive 测试本地构建时，可随时用语音或文字插话改变它的操作方向。 [原文](https://x.com/OpenAIDevs/status/2132559140262416852)
- **Antigravity**：v2.39.0 上线对话分支（Fork）与自带 Gemini API Key，并推出冬季雪天主题。；技巧：做设计或写代码想同时试两条路时，直接 Fork 当前对话即可。 [原文](https://www.producthunt.com/products/google-antigravity)
- **Gemini CLI**：v0.75.0-nightly.20261214：修复 Shell 注释与换行符解析时的 Bash 单词边界对齐问题。 [原文](https://github.com/google-gemini/gemini-cli/releases/tag/v0.75.0-nightly.20261214.g1ae374fd5)

## 我能怎么用

1. **用 Hyperframes 配合 Claude Code 做一个 HTML 代码演示视频**（改进工作流；半天）
   - **第一步**：打开 https://github.com/heygen-com/hyperframes 查看文档，让 Claude Code 帮你写一个带动画的 HTML 页面并渲染成 MP4。
2. **用 TabRetake 自动化录制你的网页小工具演示**（做小工具；30 分钟）
   - **第一步**：克隆 https://github.com/gnawbit/tabretake ，用一句话让 Claude Code 或 Codex 根据你的网页地址生成录制 JSON。
3. **策划一期 B 站视频：《AI 已经能实时接管电脑和 3D 建城了》**（内容选题；半天）
   - **第一步**：收集 OpenAI Skydive 实测片段与圣家堂 144 年 3D 延时案例，用“以前截图等半天，现在视频流直接控屏”作为视频开头。
4. **试玩 Earshot 本地语音转文字，辅助中文剧本口述起草**（了解趋势；30 分钟）
   - **第一步**：打开 https://huggingface.co/spaces/rjwittams/earshot 体验本地 GPU 语音转写效果。

> 自动核验：删除 1 条出处不在原始素材里的条目

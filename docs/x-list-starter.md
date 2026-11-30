# X (Twitter) 精简高信号实操清单（与 `aihot.news` 零重叠）

> **定位说明**：行业新闻、五大厂官宣与大众快讯由 `aihot.news` 覆盖；你的 `ai-radar` X Private List 重点倾斜 **中文 AI 实操社区 + 核心工具开发者/负责人 + 海外独立开发与极客**（共 **24 位**），专门捕捉技巧、工作流、源码洞察与实战复盘。  
> **省钱降噪建议**：保持默认 `X_INCLUDE_REPLIES=false`（不拉取博主回复路人的零散闲聊），可大幅减少无效条目与 API 费用（约 **\$0.4–\$0.9 / 月**）。

---

## 一、创建 X Private List（3 分钟完成）

1. 登录 [https://x.com](https://x.com)，在左侧菜单点击 **Lists（列表）**（若折叠则在 `More` -> `Lists`）。
2. 点击右上角 **New List（新建列表）**：
   - **Name**：`AI Radar Practitioners`
   - **Description**：`Chinese AI Builders, Dev Tools & Indie Makers`
   - **Make private（设为私密）**：**务必勾选**（只有自己可见，不会通知博主）。
3. 将下方 **24 个账号** 逐一加入列表并保存。
4. 复制浏览器地址栏末尾数字，即为 `X_LIST_ID`：
   ```text
   https://x.com/i/lists/1234567890123456789
   ```

---

## 二、优化版 24 位高信号账号清单（偏中文社区 + 开发者实操）

### 2.1 中文 AI 实操、AI 编程与独立开发主力（10 位）

| Handle | 主页直链 | 关注重点 |
| :--- | :--- | :--- |
| `@op7418` | https://x.com/op7418 | 歸藏：AI 工具实测、Prompt/设计工作流与《AIGC 周刊》 |
| `@vista8` | https://x.com/vista8 | 向阳乔木：AI 编程、Personal Agent 自动化与独立开发视角 |
| `@dotey` | https://x.com/dotey | 宝玉：AI 编程工具实测、Prompt 工程与一手英文长文精译解读 |
| `@hylarucoder` | https://x.com/hylarucoder | 海拉鲁编程客：一线 Agent 编程实战心得与踩坑代码配置 |
| `@shao__meng` | https://x.com/shao__meng | shao_meng：Web 与 AI 工程实践、论文及开源项目拆解 |
| `@goocarlos` | https://x.com/goocarlos | Luyu Zhang（Dify 创始人）：Agent 框架、LLMOps 与应用落地洞察 |
| `@oran_ge` | https://x.com/oran_ge | Orange：AI 产品洞察、Agent 架构与模型能力边界点评 |
| `@tinyfool` | https://x.com/tinyfool | 郝培强：AI Coding、工程视角与长线思考 |
| `@AxtonLiu` | https://x.com/AxtonLiu | Axton Liu：AI 独立开发、出海工具与实操教程 |
| `@lijigang` | https://x.com/lijigang | 李继刚：深度 Prompt 结构化探索与语义卡片玩法 |

### 2.2 核心工具一线负责人 & 开发者官方号（8 位）

| Handle | 主页直链 | 关注重点 |
| :--- | :--- | :--- |
| `@thsottiaux` | https://x.com/thsottiaux | Tibo（OpenAI Codex 负责人）：Codex 基础设施、新特性与限额一手动态 |
| `@bcherny` | https://x.com/bcherny | Boris Cherny（Claude Code 创建者）：一线工程用法与 Agent 工作流 |
| `@trq212` | https://x.com/trq212 | Thariq（Anthropic）：Claude Code / Skills / Agent 实战细节 |
| `@OfficialLoganK` | https://x.com/OfficialLoganK | Logan Kilpatrick（Google）：AI Studio / Gemini API 开发者一手动态 |
| `@googledevs` | https://x.com/googledevs | Google for Developers：开发者工具、Gemini API、Android/Web 集成更新 |
| `@antigravity` | https://x.com/antigravity | Google Antigravity：Antigravity 新能力与工作流演示 |
| `@ClaudeDevs` | https://x.com/ClaudeDevs | Claude Developers：Anthropic API、MCP 与 Claude Code 工程技巧 |
| `@OpenAIDevs` | https://x.com/OpenAIDevs | OpenAI Developers：Codex CLI、Agents SDK 与开发者更新 |

### 2.3 海外极客实操 & AI 独立开发（6 位）

| Handle | 主页直链 | 关注重点 |
| :--- | :--- | :--- |
| `@tibo_maker` | https://x.com/tibo_maker | Tibo Maker：AI Micro-SaaS 矩阵与独立开发增长实战 |
| `@karpathy` | https://x.com/karpathy | Andrej Karpathy：大模型底层原理、Vibe Coding 与教育级长文 |
| `@simonw` | https://x.com/simonw | Simon Willison：LLM CLI、SQLite、本地工具实测与安全边界分析 |
| `@swyx` | https://x.com/swyx | Latent Space 主理人：AI Engineer 工程共识与深度访谈提炼 |
| `@steipete` | https://x.com/steipete | Peter Steinberger：macOS / CLI / Agentic Coding 极客工具与开源实践 |
| `@levelsio` | https://x.com/levelsio | Pieter Levels：AI 独立开发、快速试错与一人公司实战 |

---

## 三、如何查询与控制 `twitterapi.io` 费用

- **按量单价**：**\$0.15 / 1,000 条推文**（单次接口请求最低扣 15 credits ≈ \$0.00015）。
- **增量防重机制**：`ai-radar` 会自动把上次抓到的最新时间戳保存在 SQLite（云端同步在 `state/ai_radar.db`）的 `source_state` 表中，下次只拉增量新推文。
- **查询余额与用量**：
  1. 登录 [https://twitterapi.io](https://twitterapi.io) 控制台（Dashboard），可直接查看剩余 **Credits**（\$1 = 100,000 credits）与每日请求消耗曲线。
  2. 也可在本地或终端用 API 查询账号信息与剩余额度（见平台 Dashboard 提供的 Account / Info 接口文档）。

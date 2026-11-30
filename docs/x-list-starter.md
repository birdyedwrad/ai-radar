# X (Twitter) 精简高信号实操清单（与 `aihot.news` 零重叠）

> **定位说明**：行业新闻、五大厂官宣与大众快讯由 `aihot.news` 覆盖；你的 `ai-radar` X Private List 只保留 **18 位一线工具作者、架构师与中文实操博主**，专门捕捉技巧、工作流、源码洞察与深度长推。  
> **省钱降噪建议**：保持默认 `X_INCLUDE_REPLIES=false`（不拉取博主回复路人的零散闲聊），可大幅减少无效条目与 API 费用（约 **\$0.3–\$0.8 / 月**）。

---

## 一、创建 X Private List（3 分钟完成）

1. 登录 [https://x.com](https://x.com)，在左侧菜单点击 **Lists（列表）**（若折叠则在 `More` -> `Lists`）。
2. 点击右上角 **New List（新建列表）**：
   - **Name**：`AI Radar Practitioners`
   - **Description**：`Coding Agents, Tools & Deep Engineering (No PR noise)`
   - **Make private（设为私密）**：**务必勾选**（只有自己可见，不会通知博主）。
3. 将下方 **18 个账号** 逐一加入列表并保存。
4. 复制浏览器地址栏末尾数字，即为 `X_LIST_ID`：
   ```text
   https://x.com/i/lists/1234567890123456789
   ```

---

## 二、精简版 18 位高信号账号清单

### 2.1 Coding Agent 与工具一线作者（6 位）

| Handle | 主页直链 | 关注重点 |
| :--- | :--- | :--- |
| `@bcherny` | https://x.com/bcherny | Boris Cherny（Claude Code 创建者）：一线工程用法与 Agent 工作流 |
| `@trq212` | https://x.com/trq212 | Thariq（Anthropic）：Claude Code / Skills / Agent 实战细节 |
| `@alexalbert__` | https://x.com/alexalbert__ | Alex Albert（Anthropic）：Prompt Engineering 与 Claude 开发者技巧 |
| `@OfficialLoganK` | https://x.com/OfficialLoganK | Logan Kilpatrick（Google）：AI Studio / Gemini API 开发者一手新特性 |
| `@mckaywrigley` | https://x.com/mckaywrigley | AI Coding 工作流、Agent UI 与实操 Demo |
| `@steipete` | https://x.com/steipete | Peter Steinberger：macOS / CLI / Agentic Coding 极客工具与开源实践 |

### 2.2 深度评测、底层原理与工程架构（7 位）

| Handle | 主页直链 | 关注重点 |
| :--- | :--- | :--- |
| `@karpathy` | https://x.com/karpathy | Andrej Karpathy：大模型底层原理、Vibe Coding 与教育级长文 |
| `@simonw` | https://x.com/simonw | Simon Willison：LLM CLI、SQLite、本地工具实测与安全边界分析 |
| `@swyx` | https://x.com/swyx | Latent Space 主理人：AI Engineer 工程共识与深度访谈提炼 |
| `@rasbt` | https://x.com/rasbt | Sebastian Raschka：论文精读、从零手写模型与架构拆解 |
| `@emollick` | https://x.com/emollick | Ethan Mollick：模型真实能力边界评测与工作流实证 |
| `@mattshumer_` | https://x.com/mattshumer_ | Matt Shumer：开源模型实验、评测与 Agent 工具链 |
| `@GergelyOrosz` | https://x.com/GergelyOrosz | The Pragmatic Engineer：一线工程团队真实使用 AI 研发的数据与复盘 |

### 2.3 中文实操派与独立开发（5 位）

| Handle | 主页直链 | 关注重点 |
| :--- | :--- | :--- |
| `@op7418` | https://x.com/op7418 | 歸藏：AI 工具评测、Prompt/工作流实战与高频高质量技巧 |
| `@vista8` | https://x.com/vista8 | 向阳乔木：AI 编程、Agent 自动化与日常提效实践 |
| `@oran_ge` | https://x.com/oran_ge | Orange：AI 产品洞察、独立开发与技术趋势点评 |
| `@tinyfool` | https://x.com/tinyfool | 郝培强：AI Coding、工程视角与长线思考 |
| `@levelsio` | https://x.com/levelsio | Pieter Levels：AI 独立开发、快速试错与一人公司实战 |

---

## 三、如何查询与控制 `twitterapi.io` 费用

- **按量单价**：**\$0.15 / 1,000 条推文**（单次接口请求最低扣 15 credits ≈ \$0.00015）。
- **增量防重机制**：`ai-radar` 会自动把上次抓到的最新时间戳保存在 SQLite（云端同步在 `state/ai_radar.db`）的 `source_state` 表中，下次只拉增量新推文。
- **查询余额与用量**：
  1. 登录 [https://twitterapi.io](https://twitterapi.io) 控制台（Dashboard），可直接查看剩余 **Credits**（\$1 = 100,000 credits）与每日请求消耗曲线。
  2. 也可在本地或终端用 API 查询账号信息与剩余额度（见平台 Dashboard 提供的 Account / Info 接口文档）。

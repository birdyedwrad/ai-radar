# AI Radar —— `aihot.news` 互补版 AI 每日深度情报雷达

`ai-radar` 是一个面向个人开发者与技术创作者的轻量级 AI 情报聚合与自动早报工具（Python 3.11+，外部依赖仅 `PyYAML`），专注补齐大众资讯站（如 `aihot.news`）未系统覆盖的 **5 块高价值盲区**：

- **核心工具更新与 Changelog**：Claude Code、OpenAI Codex CLI、Gemini CLI、MCP 协议与 SDK Releases Atom、Google Antigravity 博客。
- **YouTube 长视频与播客精选**：自动剔除 Shorts（`playlist_id=UULF...`），7 天长内容窗口，区分 `[看演示]` 与 `[傍晚健身纯听]`。
- **GitHub 新工具与新兴 Skills**：GitHub Trending + 近 7 天新兴 `MCP / Claude Code / Agent Skill` 高潜仓库检索。
- **Hacker News 硬核讨论与 Show HN**：AI 工程讨论与独立开发者首发项目。
- **Tier 2 可选扩展**：`X_PROVIDER`（支持 `twitterapi_io` 拉取精简 18 人实操 Private List）+ `LLM_PROVIDER=openai_compatible`（接入 `glm-4.7-flash` / `qwen3.8-flash` / `deepseek-flash` 自动生成中文早报与静态网页）。
- **云端零开机方案（GitHub Actions + GitHub Pages）**：无需保持 Mac 开机，每天定时自动抓取、总结并发布到个人静态网页。

---

## 1. 架构与目录结构

```text
ai-radar/
├── config/
│   └── sources.yaml                # Tier 1 数据源与 AI 关键词过滤配置
├── docs/
│   └── x-list-starter.md           # X Private List 创建指南与 39 个高信号账号清单
├── prompts/
│   └── daily-briefing.md           # Claude Desktop / ChatGPT Desktop 早报提示词
├── scripts/
│   ├── run_daily.sh                # 一键执行入口（自动调用 .venv）
│   └── com.ai-radar.daily.plist.example  # macOS launchd 每日 07:00 定时任务模板
├── src/ai_radar/
│   ├── config.py                   # .env 与 sources.yaml 加载、正则边界关键词过滤
│   ├── models.py                   # RadarItem / SourceRunResult、URL 规范化与日期解析
│   ├── http_client.py              # stdlib urllib 封装（gzip/deflate、重试、JSON POST）
│   ├── storage.py                  # WAL 模式 SQLite（条目去重、跨天状态与游标持久化）
│   ├── renderer.py                 # 生成 YYYY-MM-DD-raw.md、latest-raw.md 与 latest-report.json
│   ├── cli.py                      # 并发调度、时间窗裁剪、跨源去重与 CLI 入口
│   ├── fetchers/                   # Tier 1 抓取器（aihot / rss+youtube / hackernews / html_light）
│   └── providers/                  # Tier 2 扩展（x_provider / llm_provider，默认 disabled）
├── tests/                          # stdlib unittest 单元测试
├── data/                           # 运行期产物（已 gitignore）
│   ├── radar.db                    # SQLite 状态库
│   ├── daily/
│   │   ├── latest-raw.md           # 最新原始聚合 Markdown（供桌面端 AI 读取）
│   │   ├── YYYY-MM-DD-raw.md       # 按日归档原始 Markdown
│   │   ├── latest-report.json      # 各源抓取统计与状态报告
│   │   └── latest-briefing.md      # （仅开启 Tier 2 LLM 时生成）自动总结早报
│   └── logs/                       # launchd 日志目录
├── .env.example                    # 环境变量示例
├── pyproject.toml
└── requirements.txt
```

---

## 2. Tier 1 快速上手（零额外费用）

### 2.1 创建虚拟环境并安装依赖

```bash
cd /Users/YOUR_USERNAME/Developer/ai-radar
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e . --no-build-isolation
```

> 可选：如需自定义时间窗（默认 `48` 小时）或时区（默认 `Asia/Shanghai`），先复制配置模板：
> ```bash
> cp .env.example .env
> ```

### 2.2 手动运行一次每日抓取

```bash
./scripts/run_daily.sh
```

常用调试参数：
- `./scripts/run_daily.sh --hours 72`：临时放宽抓取时间窗为 72 小时
- `./scripts/run_daily.sh --include-seen`：当日重跑时仍输出今日之前已入库的条目
- `./scripts/run_daily.sh --skip-llm`：即使配置了 Tier 2 LLM 也跳过总结步骤

运行完成后，查看生成的原始汇总文件：
- `data/daily/latest-raw.md`
- `data/daily/latest-report.json`

---

## 3. 搭配 Claude Desktop / ChatGPT Desktop 定时生成早报（Tier 1 推荐）

无需额外 API 账单，直接复用你已有的桌面端订阅即可：

1. 确保每天早上 `data/daily/latest-raw.md` 已通过手动执行或 macOS `launchd` 更新完成（建议抓取出错前预留 10 分钟，例如 `07:00` 抓取，`07:10` 总结）。
2. 打开 **Claude Desktop** 或 **ChatGPT Desktop**（确保已授予对 `/Users/YOUR_USERNAME/Developer/ai-radar/data/daily` 目录的本地文件读取权限 / MCP Filesystem 访问权限）。
3. 创建一个每天 `07:10` 触发的 **Scheduled Task / 定时任务**，将 [prompts/daily-briefing.md](prompts/daily-briefing.md) 的内容粘贴为任务指令，并加上项目路径说明，例如：
   ```text
   请读取本地文件 `/Users/YOUR_USERNAME/Developer/ai-radar/data/daily/latest-raw.md`，
   并严格按照 `/Users/YOUR_USERNAME/Developer/ai-radar/prompts/daily-briefing.md` 中的规则输出今日 AI 早报。
   ```
4. 提示词已固定输出 **五大厂重大发布与更新**、**官方社区演示 & 实用 AI 技巧（单源不压分）**、**YouTube 精选（看演示 / 傍晚健身纯听）** 和 **灵感火花（≤2 条）** 四个板块，阅读时间控制在 10–15 分钟。

---

## 4. macOS `launchd` 自动定时抓取（每天 07:00）

仓库提供的 [scripts/com.ai-radar.daily.plist.example](scripts/com.ai-radar.daily.plist.example) 是未激活模板（**不会预先自动加载**），请按以下步骤手动启用：

1. 创建日志目录并复制 plist 模板：
   ```bash
   mkdir -p data/logs
   cp scripts/com.ai-radar.daily.plist.example ~/Library/LaunchAgents/com.ai-radar.daily.plist
   ```
2. 编辑 `~/Library/LaunchAgents/com.ai-radar.daily.plist`，将其中所有的 `/Users/YOUR_USERNAME/Developer/ai-radar` 替换为你的实际绝对路径（`RunAtLoad` 默认保持 `false`）。
3. 加载并验证定时任务：
   ```bash
   launchctl load ~/Library/LaunchAgents/com.ai-radar.daily.plist
   launchctl list | grep ai-radar
   ```
4. 如需立即测试一次任务配置是否正确，可执行：
   ```bash
   launchctl start com.ai-radar.daily
   ```
   日志将写入 `data/logs/launchd.out.log` 与 `data/logs/launchd.err.log`。如需停用，执行 `launchctl unload ~/Library/LaunchAgents/com.ai-radar.daily.plist`。

---

## 5. 3 步升级到 Tier 2（可选：X 动态 + 全自动 LLM 总结）

当你希望在无人值守模式下同时收录 X（Twitter）动态，或在本地直接产出 `data/daily/latest-briefing.md` 时，只需修改 `.env`：

### 第 1 步：准备 X 数据源（按需开启）
参考 [docs/x-list-starter.md](docs/x-list-starter.md) 创建好私密列表（记录 `X_LIST_ID`）或整理高信号账号列表（`X_HANDLES`）。

### 第 2 步：在 `.env` 配置 Tier 2 Provider

**选项 A：开启 X 抓取（`twitterapi_io` 或 `socialdata` 二选一）**
```env
# 方案 1：twitterapi.io（基于 X List，自动保存增量 sinceTime 避免重复计费）
X_PROVIDER=twitterapi_io
X_API_KEY=你的_twitterapi_io_key
X_LIST_ID=你的_x_list_id

# 方案 2：SocialData（基于批量 from: + filter:self_threads 检索并自动补全父推文）
# X_PROVIDER=socialdata
# X_API_KEY=你的_socialdata_bearer_token
# X_HANDLES=OpenAI,AnthropicAI,GoogleDeepMind,karpathy,simonw,op7418
```

**选项 B：开启 OpenAI 兼容自动总结（支持 GLM-4.7-Flash / DeepSeek / Gemini OpenAI 兼容端点等）**
```env
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_API_KEY=你的_llm_api_key
LLM_MODEL=glm-4.7-flash
```
> 常见兼容配置示例：
> - DeepSeek：`LLM_BASE_URL=https://api.deepseek.com/v1`，`LLM_MODEL=deepseek-chat`
> - Gemini OpenAI 兼容层：`LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai`，`LLM_MODEL=gemini-2.5-flash`

### 第 3 步：运行并查看自动早报
```bash
./scripts/run_daily.sh
```
运行后除了 `data/daily/latest-raw.md`，还会自动生成 `data/daily/YYYY-MM-DD-briefing.md`、`data/daily/latest-briefing.md`，并自动渲染为单文件 HTML 页面与归档索引：
- `data/daily/YYYY-MM-DD-briefing.html` / `data/daily/latest-briefing.html`（瑞士国际主义印刷网格风格，零外部 CDN，双击即开）
- `data/daily/index.html`（往期早报历史归档页，支持按日期或关键词即时检索）

> **选 C（桌面端定时任务）绑定 HTML 渲染**：桌面端生成中文早报后保存为 `data/daily/YYYY-MM-DD-briefing.md`（或覆盖 `data/daily/latest-briefing.md`），执行一行命令即可同步出精美 HTML 与归档页：
> ```bash
> ./scripts/render_html.sh --open
> ```
> 如需对历史期数批量刷新样式，执行 `./scripts/render_html.sh --rebuild-all`。

---

## 6. 合规与防踩坑说明

- **严禁调用桌面端 CLI 无头模式**：本仓库绝不调用 `claude -p`、`codex exec`、`agy -p` 等订阅客户端命令行工具。
- **严禁抓取受限非官方代理与浏览器会话**：不使用 Nitter、XCancel、Twiiit、Twitter Syndication、RSSHub Twitter/Reddit 路由，不读取浏览器 Cookie，不使用 Chrome CDP 模拟登录抓网页。
- **X 费用防呆**：`X_PROVIDER` 默认为 `none`（零网络请求）；启用 `twitterapi_io` 或 `socialdata` 后，增量时间戳游标会自动保存在 `data/radar.db` 的 `source_state` 表中，避免重复拉取旧推文。
- **aihot.news 406 防护**：`aihot` 抓取器使用官方允许的 `User-Agent` 与 `Accept-Encoding: gzip` 请求头，请勿随意改为通用爬虫头。
- **Antigravity 页面可选性**：`antigravity.google/blog` 若暂不可达，已标记 `optional: true`，会平稳降级而不会中断整体抓取。

---

## 7. 云端零开机自动化（GitHub Actions + GitHub Pages，路线 A1）

仓库已内置 [.github/workflows/daily-radar.yml](.github/workflows/daily-radar.yml)，无需本地 Mac 开机即可每天北京时间 `07:17` 自动执行抓取、总结并将最新早报与往期归档发布到 GitHub Pages：

1. 将本仓库推送到你的 **Public** GitHub 仓库（Public 仓库可免费无限运行 Actions 并使用 GitHub Pages）。
2. 在仓库 `Settings -> Pages -> Build and deployment -> Source` 中选择 **GitHub Actions**。
3. 在仓库 `Settings -> Secrets and variables -> Actions -> Repository secrets` 中按需添加：
   - **LLM 总结（三选一，推荐国内合规按量/免费 API）**：
     - `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`（例如智谱免费 `glm-4.7-flash`、阿里云百炼 `qwen3.8-flash` 或 DeepSeek `deepseek-flash`）。
   - **X 实操流（可选）**：
     - `X_API_KEY`（`twitterapi.io` API Key）与 `X_LIST_ID`（精简版 Private List ID，参考 [docs/x-list-starter.md](docs/x-list-starter.md)）。
4. 去 `Actions -> Daily AI Radar -> Run workflow` 手动触发一次验证，完成后即可通过 `https://<你的用户名>.github.io/<仓库名>/` 阅读今日早报（`archive.html` 为历史归档检索页）。
5. 每次运行会把去重库与归档产物持久化在 `state/` 目录（`RADAR_DATA_DIR=state`），避免重复抓取与重复扣费。

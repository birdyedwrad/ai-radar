#!/usr/bin/env bash
# Cloud Run Job 入口：拉最新代码 → 抓取 + Gemini 写日报 → 把 state/ 提交推送回 GitHub。
# 推送后由 GitHub 的 deploy-pages.yml 发布网站。代码每次运行时现拉，改代码不用重建镜像。
#
# 需要的环境变量（由 Secret Manager / 部署配置注入）：
#   GH_TOKEN      GitHub 细粒度令牌（只对 ai-radar 仓库有 Contents 读写权限）
#   GH_REPO       例如 birdyedwrad/ai-radar
#   LLM_API_KEY / LLM_BASE_URL / LLM_MODEL
#   X_API_KEY / X_LIST_ID（可选）
#   HF_TOKEN（可选，Hugging Face 只读令牌；不填也行，被限流时用最近 3 天的缓存）
set -euo pipefail

: "${GH_TOKEN:?missing GH_TOKEN}"
: "${GH_REPO:?missing GH_REPO}"
WORK=/tmp/ai-radar

echo "[entry] cloning ${GH_REPO}"
rm -rf "${WORK}"
git clone --quiet --depth 30 "https://x-access-token:${GH_TOKEN}@github.com/${GH_REPO}.git" "${WORK}"
cd "${WORK}"
pip install --quiet --no-deps --no-build-isolation -e .

export RADAR_DATA_DIR=state
export GITHUB_TOKEN="${GH_TOKEN}"   # GitHub 搜索接口限流更宽
if [[ -n "${LLM_API_KEY:-}" ]]; then export LLM_PROVIDER=openai_compatible; else export LLM_PROVIDER=none; fi
if [[ -n "${X_API_KEY:-}" && -n "${X_LIST_ID:-}" ]]; then export X_PROVIDER="${X_PROVIDER:-twitterapi_io}"; else export X_PROVIDER=none; fi

echo "[entry] running ai-radar"
ai-radar

rm -f state/*.db-wal state/*.db-shm
git config user.name "ai-radar-cloud-run"
git config user.email "ai-radar-cloud-run@users.noreply.github.com"
git add state/
if git diff --cached --quiet; then
  echo "[entry] no state changes"
  exit 0
fi
git commit --quiet -m "chore(radar): daily update $(TZ=Asia/Shanghai date +%Y-%m-%d)"
for i in 1 2 3; do
  if git push --quiet origin HEAD:main; then echo "[entry] pushed"; exit 0; fi
  echo "[entry] push rejected, rebasing (try ${i})"
  git pull --quiet --rebase origin main
done
echo "[entry] push failed after retries" >&2
exit 1

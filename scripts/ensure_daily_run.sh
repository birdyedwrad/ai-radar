#!/usr/bin/env bash
# Mac 兜底：检查今天（北京时间）main 上有没有日报提交（主力是 Google Cloud Run，07:17），
# 也没有成功或正在运行的 GitHub "Daily AI Radar" 备用工作流，就手动触发备用工作流。
# 由 launchd 每天 08:05 调用（Mac 睡眠错过时，醒来后会补跑）。
# 用法：./scripts/ensure_daily_run.sh        检查并按需触发
#       ./scripts/ensure_daily_run.sh --dry  只检查不触发
set -euo pipefail

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
REPO="birdyedwrad/ai-radar"
WORKFLOW="daily-radar.yml"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="${SCRIPT_DIR}/../data/logs"
mkdir -p "${LOG_DIR}"
LOG="${LOG_DIR}/ensure-daily.log"

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" | tee -a "${LOG}"; }

# 北京时间今天 00:00 对应的 UTC 时间
since_utc="$(TZ=Asia/Shanghai date -j -f '%Y-%m-%d %H:%M:%S' "$(TZ=Asia/Shanghai date '+%Y-%m-%d') 00:00:00" '+%s')"

# 主力是 Google Cloud（每天 07:17 的 Cloud Run Job），它跑完会往 main 推一个 "daily update" 提交。
since_iso="$(date -u -r "${since_utc}" '+%Y-%m-%dT%H:%M:%SZ')"
cloud_ok="$(gh api "repos/${REPO}/commits?sha=main&since=${since_iso}&per_page=50" \
  --jq '[.[] | select(.commit.message | startswith("chore(radar): daily update"))] | length' 2>>"${LOG}")" || cloud_ok=0
if [[ "${cloud_ok}" -gt 0 ]]; then
  log "今天已有 ${cloud_ok} 个日报提交（Cloud Run 或 GitHub），无需触发"
  exit 0
fi

runs_json="$(gh run list --repo "${REPO}" --workflow "${WORKFLOW}" --limit 20 \
  --json createdAt,status,conclusion,event 2>>"${LOG}")" || { log "gh 调用失败（未登录或网络问题），跳过"; exit 1; }

today_ok="$(python3 -c '
import json, sys
from datetime import datetime
since = int(sys.argv[1])
runs = json.loads(sys.argv[2])
ok = [r for r in runs
      if int(datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00")).timestamp()) >= since
      and (r["status"] != "completed" or r["conclusion"] == "success")]
print(len(ok))
' "${since_utc}" "${runs_json}")"

if [[ "${today_ok}" -gt 0 ]]; then
  log "今天已有 ${today_ok} 次运行（成功或进行中），无需触发"
  exit 0
fi

if [[ "${1:-}" == "--dry" ]]; then
  log "今天还没有运行（--dry，不触发）"
  exit 0
fi

gh workflow run "${WORKFLOW}" --repo "${REPO}" --ref main >>"${LOG}" 2>&1
log "今天还没有运行，已手动触发 ${WORKFLOW}"

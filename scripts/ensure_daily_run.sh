#!/usr/bin/env bash
# Mac 兜底：检查 GitHub Actions 今天（北京时间）有没有成功或正在运行的 "Daily AI Radar"，
# 没有就手动触发一次。由 launchd 每天 08:05 调用（Mac 睡眠错过时，醒来后会补跑）。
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

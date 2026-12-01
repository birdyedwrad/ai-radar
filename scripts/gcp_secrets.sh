#!/usr/bin/env bash
# 把运行需要的密钥存进 Google Secret Manager（屏幕上不显示，也不会打印）。
# Gemini / X 的密钥直接从本地 .env 读取；GitHub 令牌需要你粘贴。
# 用法：./scripts/gcp_secrets.sh            存全部
#       ./scripts/gcp_secrets.sh github     只更新 GitHub 令牌
#       ./scripts/gcp_secrets.sh hf         只存 Hugging Face 令牌，并直接接到每日任务上（不用重新部署）
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/gcp_config.sh

put_secret() {  # name value
  local name="$1" value="$2"
  if gcloud secrets describe "$name" --project "$PROJECT" >/dev/null 2>&1; then
    printf '%s' "$value" | gcloud secrets versions add "$name" --project "$PROJECT" --data-file=- >/dev/null
  else
    printf '%s' "$value" | gcloud secrets create "$name" --project "$PROJECT" --replication-policy=automatic --data-file=- >/dev/null
  fi
  echo "✓ $name 已保存（末尾 4 位：${value: -4}）"
}

from_env() {  # VAR -> value from .env (empty if missing)
  grep -E "^$1=" .env 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '[:space:]"' || true
}

if [[ "${1:-}" == "hf" ]]; then
  val="$(from_env HF_TOKEN)"
  if [[ -z "$val" ]]; then
    printf "请粘贴 Hugging Face 令牌（hf_ 开头），然后回车（不显示）："; IFS= read -rs val; echo
    val="${val//[[:space:]]/}"
  fi
  [[ -n "$val" ]] || { echo "没收到令牌，未保存。"; exit 1; }
  [[ "$val" == hf_* ]] || { echo "这看起来不是 Hugging Face 令牌（应以 hf_ 开头），未保存。"; exit 1; }
  put_secret radar-hf-token "$val"
  gcloud secrets add-iam-policy-binding radar-hf-token --project "$PROJECT" \
    --member "serviceAccount:${SA}" --role roles/secretmanager.secretAccessor --condition=None >/dev/null
  echo "✓ 已允许每日任务读取这个令牌"
  gcloud run jobs update "$JOB" --project "$PROJECT" --region "$REGION" \
    --update-secrets "HF_TOKEN=radar-hf-token:latest" --quiet >/dev/null
  echo "✓ 已接到每日任务 ${JOB}，下次运行生效"
  exit 0
fi

if [[ "${1:-}" != "github" ]]; then
  for pair in "radar-llm-key:LLM_API_KEY" "radar-x-key:X_API_KEY" "radar-x-list:X_LIST_ID" "radar-hf-token:HF_TOKEN"; do
    name="${pair%%:*}"; var="${pair##*:}"
    val="$(from_env "$var")"
    if [[ -z "$val" ]]; then
      printf "%s 在 .env 里是空的，请粘贴后回车（不显示）：" "$var"; IFS= read -rs val; echo
      val="${val//[[:space:]]/}"
    fi
    [[ -n "$val" ]] && put_secret "$name" "$val" || echo "- 跳过 $var（没有内容）"
  done
fi

printf "请粘贴 GitHub 令牌（github_pat_ 开头），然后回车（不显示）："
IFS= read -rs tok; echo
tok="${tok//[[:space:]]/}"
[[ -n "$tok" ]] || { echo "没收到 GitHub 令牌，未保存。"; exit 1; }
put_secret radar-gh-token "$tok"

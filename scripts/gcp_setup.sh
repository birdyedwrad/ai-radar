#!/usr/bin/env bash
# 一键配置 Google Cloud：开通服务 → 专用运行账号 → 构建并部署 Cloud Run Job → 每天 07:17 定时触发 → $5 预算提醒。
# 可以重复运行（已存在的会跳过或更新）。先运行 ./scripts/gcp_secrets.sh 存好密钥。
# 用法：./scripts/gcp_setup.sh          全部
#       ./scripts/gcp_setup.sh deploy   只重新构建部署 Job（改了 Dockerfile / 入口脚本后用）
#       ./scripts/gcp_setup.sh run      手动执行一次并等待结束
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/gcp_config.sh
step() { echo; echo "==> $*"; }

gcloud config set project "$PROJECT" >/dev/null

deploy_job() {
  step "构建镜像并部署 Cloud Run Job（首次约 3–5 分钟）"
  local secrets="GH_TOKEN=radar-gh-token:latest,LLM_API_KEY=radar-llm-key:latest"
  gcloud secrets describe radar-x-key >/dev/null 2>&1 && secrets+=",X_API_KEY=radar-x-key:latest"
  gcloud secrets describe radar-x-list >/dev/null 2>&1 && secrets+=",X_LIST_ID=radar-x-list:latest"
  gcloud secrets describe radar-hf-token >/dev/null 2>&1 && secrets+=",HF_TOKEN=radar-hf-token:latest"
  gcloud run jobs deploy "$JOB" \
    --source . \
    --region "$REGION" \
    --service-account "$SA" \
    --set-secrets "$secrets" \
    --set-env-vars "^@^GH_REPO=${GH_REPO}@LLM_BASE_URL=${LLM_BASE_URL}@LLM_MODEL=${LLM_MODEL}" \
    --cpu 1 --memory 1Gi \
    --task-timeout 30m \
    --max-retries 1 \
    --quiet
}

run_job() {
  step "手动执行一次（大约 3–8 分钟）"
  gcloud run jobs execute "$JOB" --region "$REGION" --wait
}

case "${1:-all}" in
  deploy) deploy_job; exit 0 ;;
  run) run_job; exit 0 ;;
esac

step "开通需要的服务"
gcloud services enable run.googleapis.com cloudscheduler.googleapis.com secretmanager.googleapis.com \
  cloudbuild.googleapis.com artifactregistry.googleapis.com billingbudgets.googleapis.com

step "检查密钥"
for s in radar-gh-token radar-llm-key; do
  gcloud secrets describe "$s" >/dev/null 2>&1 || { echo "缺少密钥 $s，请先运行 ./scripts/gcp_secrets.sh"; exit 1; }
done

step "专用运行账号 ${SA_NAME}"
gcloud iam service-accounts describe "$SA" >/dev/null 2>&1 \
  || gcloud iam service-accounts create "$SA_NAME" --display-name "AI Radar daily runner"
for s in radar-gh-token radar-llm-key radar-x-key radar-x-list radar-hf-token; do
  gcloud secrets describe "$s" >/dev/null 2>&1 || continue
  for try in 1 2 3 4 5 6; do   # 新建的运行账号要几十秒才在各服务里生效
    gcloud secrets add-iam-policy-binding "$s" --member "serviceAccount:${SA}" \
      --role roles/secretmanager.secretAccessor --condition=None >/dev/null 2>&1 && break
    [[ $try == 6 ]] && { echo "授权 $s 失败"; exit 1; }
    echo "运行账号还没生效，10 秒后重试（$try）"; sleep 10
  done
done

step "给 Cloud Build 默认账号补上构建权限（新项目默认缺）"
BUILD_SA="$(gcloud builds get-default-service-account --format='value(serviceAccountEmail)' 2>/dev/null \
  | sed 's#.*/##')"
if [[ -n "$BUILD_SA" ]]; then
  for role in roles/cloudbuild.builds.builder roles/serviceusage.serviceUsageConsumer; do
    gcloud projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:${BUILD_SA}" \
      --role "$role" --condition=None >/dev/null
  done
  echo "已授权 ${BUILD_SA}（新权限可能要 1–2 分钟生效）"
fi

for try in 1 2 3; do
  deploy_job && break
  [[ $try == 3 ]] && exit 1
  echo "部署失败，可能是权限还没生效，60 秒后重试（$try）"; sleep 60
done

step "允许运行账号触发这个 Job"
gcloud run jobs add-iam-policy-binding "$JOB" --region "$REGION" \
  --member "serviceAccount:${SA}" --role roles/run.invoker >/dev/null

step "每天 ${SCHEDULE}（${TIME_ZONE}）定时触发"
uri="https://run.googleapis.com/v2/projects/${PROJECT}/locations/${REGION}/jobs/${JOB}:run"
if gcloud scheduler jobs describe "$TRIGGER" --location "$REGION" >/dev/null 2>&1; then
  verb=update
else
  verb=create
fi
gcloud scheduler jobs "$verb" http "$TRIGGER" --location "$REGION" \
  --schedule "$SCHEDULE" --time-zone "$TIME_ZONE" \
  --uri "$uri" --http-method POST \
  --oauth-service-account-email "$SA" >/dev/null
echo "定时任务已就绪（${verb}）"

step "预算提醒（超过 \$5 发邮件）"
if gcloud billing budgets list --billing-account "$BILLING_ACCOUNT" --format="value(displayName)" 2>/dev/null | grep -qx "ai-radar"; then
  echo "已存在，跳过"
else
  gcloud billing budgets create --billing-account "$BILLING_ACCOUNT" --display-name "ai-radar" \
    --budget-amount 5USD --threshold-rule percent=0.5 --threshold-rule percent=1.0 \
    --filter-projects "projects/${PROJECT}" \
    || echo "（预算提醒没建成，不影响运行；可以在 Cloud 控制台 → 结算 → 预算和提醒 手动建）"
fi

echo
echo "全部完成。手动跑一次验证：./scripts/gcp_setup.sh run"

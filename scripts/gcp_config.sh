# Google Cloud 部署的公共设置（被 gcp_setup.sh / gcp_secrets.sh 引用）
PROJECT="${GCP_PROJECT:-gen-lang-client-0206520815}"   # AI Studio 里的 "Default Gemini Project"
REGION="${GCP_REGION:-us-central1}"
JOB="ai-radar-daily"
TRIGGER="ai-radar-daily-trigger"
SA_NAME="ai-radar-runner"
SA="${SA_NAME}@${PROJECT}.iam.gserviceaccount.com"
GH_REPO="birdyedwrad/ai-radar"
BILLING_ACCOUNT="${GCP_BILLING_ACCOUNT:-014BAB-E56675-3F56C8}"
LLM_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"
LLM_MODEL="gemini-4-hydrogen"
SCHEDULE="17 7 * * *"          # 每天 07:17
TIME_ZONE="Asia/Shanghai"

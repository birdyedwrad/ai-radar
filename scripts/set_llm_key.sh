#!/usr/bin/env bash
# 把 LLM 密钥写进项目的 .env（输入时屏幕不显示，也不会打印出来）。
# 用法：./scripts/set_llm_key.sh
set -euo pipefail
cd "$(dirname "$0")/.."

[[ -f .env ]] || { echo "找不到 .env，请在 ai-radar 项目里运行"; exit 1; }

printf "请粘贴 Gemini 密钥，然后按回车（屏幕上不会显示）："
IFS= read -rs key
echo
key="${key//[[:space:]]/}"
[[ -n "$key" ]] || { echo "没收到内容，什么都没改。"; exit 1; }
[[ "$key" == AIza* ]] || echo "提醒：Gemini 密钥通常以 AIza 开头，请确认没复制错。"

cp -p .env .env.bak
KEY="$key" python3 - <<'EOF'
import os, pathlib, re
p = pathlib.Path(".env")
text = p.read_text(encoding="utf-8")
line = "LLM_API_KEY=" + os.environ["KEY"]
if re.search(r"^LLM_API_KEY=.*$", text, flags=re.M):
    text = re.sub(r"^LLM_API_KEY=.*$", lambda _: line, text, count=1, flags=re.M)
else:
    text = text.rstrip("\n") + "\n" + line + "\n"
p.write_text(text, encoding="utf-8")
EOF
echo "✓ 已写入 .env（末尾 4 位：${key: -4}），旧文件备份在 .env.bak"

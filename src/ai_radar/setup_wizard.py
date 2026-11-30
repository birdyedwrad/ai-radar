"""Interactive setup wizard for local .env and GitHub Actions Secrets."""

from __future__ import annotations

import argparse
from getpass import getpass
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import urllib.error

from ai_radar.http_client import post_json

LLM_PRESETS: dict[str, tuple[str, str, str]] = {
    "1": (
        "阿里云百炼（北京，默认）",
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "qwen3.8-flash",
    ),
    "2": (
        "智谱 BigModel（免费）",
        "https://open.bigmodel.cn/api/paas/v4",
        "glm-4.7-flash",
    ),
    "3": (
        "DeepSeek（早 7 点闲时半价）",
        "https://api.deepseek.com/v1",
        "deepseek-flash",
    ),
    "4": ("自定义 OpenAI 兼容接口", "", ""),
}

_GITHUB_HTTPS_RE = re.compile(r"^https?://github\.com/([^/]+/[^/]+?)(?:\.git)?/?$", re.IGNORECASE)
_GITHUB_SSH_RE = re.compile(r"^git@github\.com:([^/]+/[^/]+?)(?:\.git)?$", re.IGNORECASE)
_X_LIST_URL_RE = re.compile(r"/lists/(\d+)", re.IGNORECASE)


def parse_github_repo(remote_url: str) -> str:
    """Extract 'owner/repo' from a GitHub HTTPS or SSH remote URL."""
    cleaned = (remote_url or "").strip()
    if not cleaned:
        return ""
    for pattern in (_GITHUB_HTTPS_RE, _GITHUB_SSH_RE):
        match = pattern.match(cleaned)
        if match:
            return match.group(1)
    if "/" in cleaned and " " not in cleaned and ":" not in cleaned:
        return cleaned.strip("/").removesuffix(".git")
    return ""


def extract_x_list_id(raw: str) -> str:
    """Extract numeric X List ID from raw digits or an x.com/i/lists/<id> URL."""
    cleaned = (raw or "").strip()
    if not cleaned:
        return ""
    if cleaned.isdigit():
        return cleaned
    match = _X_LIST_URL_RE.search(cleaned)
    if match:
        return match.group(1)
    return ""


def mask_secret(secret: str) -> str:
    """Return a safe masked preview of an API key or token."""
    cleaned = (secret or "").strip()
    if not cleaned:
        return ""
    if len(cleaned) <= 8:
        return "*" * len(cleaned)
    prefix_len = 6 if cleaned.startswith("sk-") else 4
    return f"{cleaned[:prefix_len]}...{cleaned[-4:]}"


def _looks_like_api_key(text: str) -> bool:
    cleaned = (text or "").strip()
    if not cleaned or "\n" in cleaned or "\r" in cleaned or any(ch.isspace() for ch in cleaned):
        return False
    return cleaned.startswith("sk-") or len(cleaned) >= 20


def read_macos_clipboard() -> str:
    """Read macOS clipboard safely via pbpaste; returns empty string on failure."""
    if sys.platform != "darwin" or not shutil.which("pbpaste"):
        return ""
    try:
        res = subprocess.run(
            ["pbpaste"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        return res.stdout.strip() if res.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def upsert_env_file(env_path: Path, updates: dict[str, str]) -> None:
    """Update or append key=value entries in .env while preserving comments, with 0600 mode."""
    env_path.parent.mkdir(parents=True, exist_ok=True)
    existing_lines = (
        env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    )

    remaining = dict(updates)
    new_lines: list[str] = []
    for line in existing_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            new_lines.append(line)
            continue
        key = stripped.split("=", 1)[0].strip()
        if key in remaining:
            val = remaining.pop(key)
            new_lines.append(f"{key}={val}")
        else:
            new_lines.append(line)

    if remaining:
        if new_lines and new_lines[-1].strip():
            new_lines.append("")
        for key, val in remaining.items():
            new_lines.append(f"{key}={val}")

    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    os.chmod(env_path, 0o600)


def verify_llm_credentials(
    base_url: str,
    api_key: str,
    model: str,
    timeout: int = 20,
) -> tuple[bool, str]:
    """Send a minimal chat completion ping to verify URL, key, and model."""
    cleaned_base = (base_url or "").strip().rstrip("/")
    endpoint = (
        cleaned_base
        if cleaned_base.endswith("/chat/completions")
        else f"{cleaned_base}/chat/completions"
    )
    payload = {
        "model": model.strip(),
        "messages": [{"role": "user", "content": "Hi"}],
        "max_tokens": 16,
        "temperature": 0,
    }
    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Content-Type": "application/json",
    }
    try:
        resp = post_json(endpoint, payload, headers=headers, timeout=timeout)
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            raw_err = exc.read().decode("utf-8", errors="replace").strip()
            detail = f" - {raw_err[:240]}" if raw_err else ""
        except Exception:
            detail = ""
        return False, f"HTTP {exc.code}{detail}"
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"

    if isinstance(resp, dict) and isinstance(resp.get("choices"), list) and resp["choices"]:
        return True, "连接成功，模型响应正常"
    return False, f"返回格式异常: {str(resp)[:200]}"


def _detect_origin_repo(project_root: Path) -> str:
    try:
        res = subprocess.run(
            ["git", "-C", str(project_root), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            return parse_github_repo(res.stdout)
    except OSError:
        pass
    return ""


def _ensure_gh_authenticated() -> bool:
    if not shutil.which("gh"):
        print("未检测到 GitHub CLI (`gh`)。请先安装: brew install gh")
        return False

    status = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True, check=False)
    if status.returncode == 0:
        return True

    print("检测到 `gh` 尚未登录。")
    ans = input("现在为你打开浏览器登录 GitHub CLI 吗？[Y/n]: ").strip().lower()
    if ans in ("", "y", "yes"):
        login = subprocess.run(["gh", "auth", "login", "--web", "-h", "github.com"], check=False)
        return login.returncode == 0
    return False


def _set_github_secret(repo: str, name: str, value: str) -> None:
    res = subprocess.run(
        ["gh", "secret", "set", name, "--repo", repo],
        input=value,
        text=True,
        capture_output=True,
        check=False,
    )
    if res.returncode != 0:
        err = (res.stderr or res.stdout or "").strip()
        raise RuntimeError(f"上传 Secret `{name}` 失败: {err}")


def _prompt_secret_with_clipboard(label: str, allow_clipboard: bool = True) -> str:
    clip = read_macos_clipboard() if allow_clipboard else ""
    if clip and _looks_like_api_key(clip):
        preview = mask_secret(clip)
        ans = input(f"检测到剪贴板中疑似 Key ({preview})，直接回车使用它，或输入 n 重新粘贴 [Y/n]: ").strip().lower()
        if ans in ("", "y", "yes"):
            return clip

    while True:
        val = getpass(f"请粘贴 {label}（输入时屏幕不回显，粘贴后直接回车）: ").strip()
        if val:
            return val
        print("输入为空，请重新粘贴。")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-radar-setup",
        description="Interactive wizard to configure LLM & X keys into .env and GitHub Secrets.",
    )
    parser.add_argument(
        "--repo",
        type=str,
        default="",
        help="Target GitHub repository (owner/repo). Defaults to git origin remote.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    project_root = Path(__file__).resolve().parents[2]
    print("=== AI Radar 云端一键配置向导 ===\n")

    repo = parse_github_repo(args.repo) if args.repo else _detect_origin_repo(project_root)
    if not repo:
        repo = parse_github_repo(input("请输入 GitHub 仓库名（格式如 owner/ai-radar）: ").strip())
    if not repo:
        print("未获取到有效的 GitHub 仓库地址，已退出。", file=sys.stderr)
        return 1
    print(f"目标仓库: {repo}")

    if not _ensure_gh_authenticated():
        print("未能完成 GitHub CLI 登录，无法自动上传 Secrets。", file=sys.stderr)
        return 1

    print("\n--- 第 1 步：选择 LLM 服务商 ---")
    for key, (label, _, model) in LLM_PRESETS.items():
        suffix = f" ({model})" if model else ""
        print(f"  [{key}] {label}{suffix}")

    choice = ""
    while choice not in LLM_PRESETS:
        choice = input("请选择编号 [默认 1]: ").strip() or "1"
        if choice not in LLM_PRESETS:
            print("无效选项，请输入 1-4。")

    preset_name, base_url, model = LLM_PRESETS[choice]
    if choice == "4":
        base_url = input("请输入 LLM_BASE_URL（如 https://api.example.com/v1）: ").strip()
        model = input("请输入 LLM_MODEL: ").strip()
    elif choice == "1":
        region = input("使用默认国内北京地域 (dashscope.aliyuncs.com)？如需新加坡国际站请输入 intl，否则直接回车: ").strip().lower()
        if region == "intl":
            base_url = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"

    print(f"已选定: {preset_name} | 模型: {model}")

    print("\n--- 第 2 步：配置 LLM API Key ---")
    while True:
        llm_api_key = _prompt_secret_with_clipboard("LLM_API_KEY", allow_clipboard=True)
        do_test = input("是否立即发一条极简测试请求验证 Key 是否可用？[Y/n]: ").strip().lower()
        if do_test not in ("", "y", "yes"):
            break
        ok, msg = verify_llm_credentials(base_url, llm_api_key, model)
        if ok:
            print(f"[OK] {msg}")
            break
        print(f"[失败] 连通性测试未通过: {msg}")
        retry = input("重新输入 Key？(输入 y 重填，输入 n 忽略并继续) [Y/n]: ").strip().lower()
        if retry not in ("", "y", "yes"):
            break

    print("\n--- 第 3 步：可选配置 X 社区实操流 (twitterapi.io) ---")
    enable_x = input("现在要顺便配置 X (twitterapi.io) 吗？以后随时可重跑本向导补配 [y/N]: ").strip().lower()
    x_api_key = ""
    x_list_id = ""
    if enable_x in ("y", "yes"):
        x_api_key = _prompt_secret_with_clipboard("X_API_KEY (twitterapi.io)", allow_clipboard=False)
        while not x_list_id:
            raw_list = input("请输入 X Private List ID（或直接粘贴完整列表链接 https://x.com/i/lists/...）: ").strip()
            x_list_id = extract_x_list_id(raw_list)
            if not x_list_id:
                print("未能识别出纯数字 List ID，请检查后重试。")

    print("\n--- 第 4 步：写入本地 .env 并同步到 GitHub Secrets ---")
    env_updates: dict[str, str] = {
        "LLM_PROVIDER": "openai_compatible",
        "LLM_BASE_URL": base_url,
        "LLM_API_KEY": llm_api_key,
        "LLM_MODEL": model,
    }
    if x_api_key and x_list_id:
        env_updates.update(
            {
                "X_PROVIDER": "twitterapi_io",
                "X_API_KEY": x_api_key,
                "X_LIST_ID": x_list_id,
                "X_INCLUDE_REPLIES": "false",
            }
        )

    env_path = project_root / ".env"
    upsert_env_file(env_path, env_updates)
    print(f"[OK] 已安全写入本地 {env_path}（权限 600，已被 .gitignore 忽略）")

    secrets_to_upload = {
        "LLM_BASE_URL": base_url,
        "LLM_API_KEY": llm_api_key,
        "LLM_MODEL": model,
    }
    if x_api_key and x_list_id:
        secrets_to_upload["X_API_KEY"] = x_api_key
        secrets_to_upload["X_LIST_ID"] = x_list_id

    for key, val in secrets_to_upload.items():
        _set_github_secret(repo, key, val)
        print(f"[OK] 已上传 GitHub Secret: {key} ({mask_secret(val) if 'KEY' in key else val})")

    print("\n--- 第 5 步：触发首次云端运行 ---")
    run_now = input("是否现在立即在 GitHub 云端跑一次 Daily AI Radar 验证上线？[Y/n]: ").strip().lower()
    if run_now in ("", "y", "yes"):
        trig = subprocess.run(
            ["gh", "workflow", "run", "daily-radar.yml", "--repo", repo],
            capture_output=True,
            text=True,
            check=False,
        )
        if trig.returncode == 0:
            print("[OK] 已触发云端工作流（约 1-2 分钟完成）。")
        else:
            print(f"[提示] 自动触发返回提示: {(trig.stderr or trig.stdout).strip()}")

    owner, repo_name = repo.split("/", 1)
    print("\n=== 配置完成 ===")
    print(f"- 运行进度查看: https://github.com/{repo}/actions")
    print(f"- 今日早报网页: https://{owner}.github.io/{repo_name}/")
    print(f"- 往期归档页面: https://{owner}.github.io/{repo_name}/archive.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

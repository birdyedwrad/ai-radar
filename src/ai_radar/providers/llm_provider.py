"""Tier 2 optional LLM briefing generator (OpenAI-compatible /chat/completions)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from ai_radar.config import AppConfig
from ai_radar.html_renderer import build_daily_html
from ai_radar.http_client import post_json

_DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"
_FALLBACK_SYSTEM_PROMPT = (
    "你是资深 AI 工程师与技术编辑。请阅读原始抓取 Markdown，去重并提炼重点，"
    "按四大板块输出中文每日早报：五大厂重大发布与更新、官方社区演示 & 实用 AI 技巧、"
    "YouTube 精选（看点 + 时长/直链）、灵感火花（最多 2 条）。"
)


def maybe_generate_briefing(
    config: AppConfig,
    raw_md_path: Path,
    run_date: str,
) -> Path | None:
    """Generate a daily briefing Markdown file when LLM_PROVIDER is enabled."""
    provider = (config.llm_provider or "none").strip().lower()
    if provider in ("", "none", "off", "false"):
        return None

    if provider != "openai_compatible":
        raise ValueError(f"Unsupported LLM_PROVIDER: {config.llm_provider}")

    api_key = config.llm_api_key.strip()
    model = config.llm_model.strip()
    if not api_key or not model:
        raise ValueError(
            "LLM_API_KEY and LLM_MODEL are required when LLM_PROVIDER=openai_compatible"
        )

    base_url = (config.llm_base_url or _DEFAULT_OPENAI_BASE_URL).strip().rstrip("/")
    endpoint = (
        base_url
        if base_url.endswith("/chat/completions")
        else f"{base_url}/chat/completions"
    )

    system_prompt = _load_prompt(config.prompt_path)
    raw_content = raw_md_path.read_text(encoding="utf-8")

    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"以下是 {run_date} 的 AI Radar 原始抓取摘要（源文件：{raw_md_path.name}）。"
                    f"请严格遵循系统提示词中的结构、去重规则和篇幅控制生成今日中文早报：\n\n"
                    f"{raw_content}"
                ),
            },
        ],
        "temperature": 0.3,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    timeout = max(90, int(config.http_timeout or 20))
    response = post_json(endpoint, payload, headers=headers, timeout=timeout)
    briefing_text = _extract_completion_text(response)

    config.daily_dir.mkdir(parents=True, exist_ok=True)
    dated_path = config.daily_dir / f"{run_date}-briefing.md"
    latest_path = config.daily_dir / "latest-briefing.md"

    _atomic_write_text(dated_path, briefing_text)
    _atomic_write_text(latest_path, briefing_text)
    build_daily_html(dated_path, daily_dir=config.daily_dir)
    return dated_path


def _load_prompt(prompt_path: Path) -> str:
    if prompt_path.exists():
        text = prompt_path.read_text(encoding="utf-8").strip()
        if text:
            return text
    return _FALLBACK_SYSTEM_PROMPT


def _extract_completion_text(response: Any) -> str:
    if not isinstance(response, dict):
        raise ValueError("LLM response must be a JSON object")
    choices = response.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("LLM response missing non-empty 'choices'")
    first = choices[0]
    if not isinstance(first, dict):
        raise ValueError("LLM choice entry must be a JSON object")
    message = first.get("message")
    if not isinstance(message, dict):
        raise ValueError("LLM choice missing 'message'")
    content = message.get("content")
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                parts.append(part["text"])
            elif isinstance(part, str):
                parts.append(part)
        content = "\n".join(parts)
    if not isinstance(content, str) or not content.strip():
        raise ValueError("LLM response missing message content")
    return content.strip() + "\n"


def _atomic_write_text(target: Path, content: str) -> None:
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target.name}.",
        suffix=".tmp",
        dir=str(target.parent),
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise

"""Tier 2 optional LLM briefing generator (OpenAI-compatible /chat/completions)."""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

import urllib.error

from ai_radar.briefing_check import check_briefing
from ai_radar.radar_schema import attach_meta, backfill_works, check_radar, load_taxonomy, normalize_facets, parse_llm_json, to_markdown
from ai_radar.config import AppConfig
from ai_radar.html_renderer import build_daily_html
from ai_radar.http_client import post_json

_DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"
_FALLBACK_SYSTEM_PROMPT = (
    "你是资深 AI 工程师与技术编辑。请阅读原始抓取 Markdown，去重并提炼重点，"
    "按四大板块输出中文每日早报：核心工具更新 & X 社区实操、GitHub 新工具 & HN 硬核讨论、"
    "YouTube 精选（看演示 / 傍晚健身纯听）、灵感火花（2–3 条）。"
)
_MEDIA_TAIL_RE = re.compile(r"\s*\|\s*媒体:\s*.*$")


def _compact_section_lines(section_text: str, max_summary_len: int = 300) -> str:
    compacted: list[str] = []
    for line in section_text.splitlines():
        if line.startswith("  - ") and not line.startswith("  - ["):
            cleaned = _MEDIA_TAIL_RE.sub("", line).strip()
            if len(cleaned) > max_summary_len:
                cleaned = cleaned[: max_summary_len - 1].rstrip() + "…"
            compacted.append(f"  - {cleaned[2:].strip()}" if cleaned.startswith("- ") else f"  {cleaned}" if not cleaned.startswith("  - ") else cleaned)
        else:
            compacted.append(line)
    return "\n".join(compacted)


def _trim_section_to_budget(section_text: str, budget: int) -> str:
    if len(section_text) <= budget:
        return section_text
    lines = section_text.splitlines()
    kept: list[str] = []
    used = 0
    for line in lines:
        if used + len(line) + 1 > budget:
            # Stop cleanly before starting a dangling item if we already kept some items.
            if line.startswith("- **[") and kept:
                break
            if kept:
                break
        kept.append(line)
        used += len(line) + 1
    while kept and kept[-1].startswith("### "):
        kept.pop()
    kept.append("_(本区部分条目已截断以控制上下文长度)_")
    return "\n".join(kept)


def _prepare_raw_for_llm(raw_content: str, max_chars: int = 60000) -> str:
    """Strip status tables/media URLs and budget across sections so no section is starved."""
    body = raw_content.split("\n## 抓取状态汇总", 1)[0].strip()
    parts = re.split(r"(?=^## )", body, flags=re.MULTILINE)
    header = parts[0].strip() if parts and not parts[0].startswith("## ") else ""
    sections = [p.strip() for p in parts if p.strip().startswith("## ")]

    compacted_sections = [_compact_section_lines(sec) for sec in sections]
    if not compacted_sections:
        return body[:max_chars]

    joined = "\n\n".join(([header] if header else []) + compacted_sections)
    if len(joined) <= max_chars:
        return joined

    remaining_budget = max(4000, max_chars - len(header) - 200)
    per_sec_base = remaining_budget // len(compacted_sections)

    # Give surplus from shorter sections to longer sections (e.g., X or community).
    surplus = 0
    short_flags = [len(sec) <= per_sec_base for sec in compacted_sections]
    for sec, is_short in zip(compacted_sections, short_flags):
        if is_short:
            surplus += per_sec_base - len(sec)

    long_count = sum(1 for is_short in short_flags if not is_short)
    extra_per_long = (surplus // long_count) if long_count else 0

    trimmed_sections = [
        sec if is_short else _trim_section_to_budget(sec, per_sec_base + extra_per_long)
        for sec, is_short in zip(compacted_sections, short_flags)
    ]
    return "\n\n".join(([header] if header else []) + trimmed_sections)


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
    profile_text = _load_profile(config.project_root / "config" / "profile.yaml")
    if profile_text:
        system_prompt = f"{system_prompt}\n\n---\n\n## 读者画像（config/profile.yaml）\n\n```yaml\n{profile_text}\n```\n"
    raw_content = raw_md_path.read_text(encoding="utf-8")
    compact_raw = _prepare_raw_for_llm(raw_content)

    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"以下是 {run_date} 的 AI Radar 原始抓取摘要（源文件：{raw_md_path.name}）。"
                    f"请严格遵循系统提示词，只输出一个 JSON 对象。"
                    f"提醒：entries 写 16–24 条（work 8–10、tip+update 6–10、opinion 2–4），top 恰好 3 条。"
                    f"work 要从『官方点名的社区作品』和『可以直接试的 AI 作品与应用』两个板块里挑，"
                    f"Hugging Face Spaces、Product Hunt、TapTap、B站公开赛只要板块里有内容就各至少选 1 条；"
                    f"每个出现过更新或技巧的 Agent 工具各一张 agent_cards；"
                    f"work 要填 category 和 pipeline，并写 summaries 和 routes；"
                    f"每条都要写大白话的 plain、relevance，并标 level。\n\n"
                    f"{compact_raw}"
                ),
            },
        ],
        "temperature": 0.3,
        "max_tokens": 12000,
    }
    if "dashscope" in base_url.lower():
        payload["enable_thinking"] = False
    if _is_gemini(base_url):
        # Thinking tokens are billed as output: keep reasoning light, and leave room so JSON is not cut off.
        payload["max_tokens"] = 24000
        payload["reasoning_effort"] = os.environ.get("LLM_REASONING_EFFORT", "low").strip() or "low"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    timeout = max(300 if _is_gemini(base_url) else 180, int(config.http_timeout or 20))
    payload["response_format"] = {"type": "json_object"}
    try:
        response = post_json(endpoint, payload, headers=headers, timeout=timeout)
    except urllib.error.HTTPError as exc:
        if exc.code != 400:
            raise
        # Provider rejected an optional field (JSON mode / reasoning_effort): retry with the prompt alone.
        payload.pop("response_format", None)
        payload.pop("reasoning_effort", None)
        if not _is_gemini(base_url):
            payload["max_tokens"] = 8192
        response = post_json(endpoint, payload, headers=headers, timeout=timeout)
    completion = _extract_completion_text(response)
    usage = _usage_report(response, model)
    if usage:
        print(f"[info] LLM usage: {json.dumps(usage, ensure_ascii=False)}", file=sys.stderr)

    config.daily_dir.mkdir(parents=True, exist_ok=True)
    dated_path = config.daily_dir / f"{run_date}-briefing.md"
    latest_path = config.daily_dir / "latest-briefing.md"

    try:
        doc = parse_llm_json(completion, run_date)
    except (ValueError, json.JSONDecodeError):
        if completion.lstrip().startswith(("{", "```")):
            # Truncated or malformed JSON: fail loudly so today's items stay pending for the next run.
            raise ValueError("LLM returned malformed JSON (possibly truncated by max_tokens)")
        doc = None

    if doc is not None:
        doc.model = model
        doc.usage = usage
        normalize_facets(doc, load_taxonomy(config.project_root / "config" / "profile.yaml"))
        check_radar(doc, raw_content)
        backfill_works(doc, raw_content)
        attach_meta(doc, raw_content)
        if doc.removed or doc.number_warnings:
            print(f"[warn] briefing check: {doc.check_summary}", file=sys.stderr)
        _atomic_write_text(
            config.daily_dir / f"{run_date}-radar.json",
            json.dumps(doc.to_dict(), ensure_ascii=False, indent=1) + "\n",
        )
        briefing_text = to_markdown(doc)
        check_payload = {"summary": doc.check_summary, "removed_items": doc.removed, "number_warnings": doc.number_warnings,
                         "model": model, "usage": usage}
    else:
        # Legacy Markdown briefing (older prompt or a model that ignored JSON mode).
        briefing_text, check_report = check_briefing(completion, raw_content)
        if check_report.summary():
            print(f"[warn] briefing check: {check_report.summary()}", file=sys.stderr)
        check_payload = check_report.to_dict()

    _atomic_write_text(dated_path, briefing_text)
    _atomic_write_text(latest_path, briefing_text)
    _atomic_write_text(
        config.daily_dir / f"{run_date}-briefing-check.json",
        json.dumps(check_payload, ensure_ascii=False, indent=2) + "\n",
    )
    build_daily_html(dated_path, daily_dir=config.daily_dir)
    return dated_path


def _is_gemini(base_url: str) -> bool:
    return "generativelanguage.googleapis.com" in base_url.lower()


# Paid list prices, USD per 1M tokens (input, output incl. thinking). Used only for a rough cost line.
# Gemini 3.8 Flash uses the 2027 price (the promo ends 2026-12-31), so the estimate errs high.
_PRICES_PER_M: dict[str, tuple[float, float]] = {
    "gemini-4-hydrogen": (1.50, 7.50),
    "gemini-3.8-flash": (1.50, 7.50),
    "gemini-3.5-flash-lite": (0.30, 2.50),
}


def _usage_report(response: Any, model: str) -> dict[str, Any]:
    """Token counts from an OpenAI-style response, plus a rough USD estimate for known models."""
    usage = response.get("usage") if isinstance(response, dict) else None
    if not isinstance(usage, dict):
        return {}
    try:
        prompt = int(usage.get("prompt_tokens") or 0)
        completion = int(usage.get("completion_tokens") or 0)
    except (TypeError, ValueError):
        return {}
    report: dict[str, Any] = {"prompt_tokens": prompt, "completion_tokens": completion}
    details = usage.get("completion_tokens_details")
    if isinstance(details, dict) and details.get("reasoning_tokens") is not None:
        report["reasoning_tokens"] = int(details.get("reasoning_tokens") or 0)
    total = int(usage.get("total_tokens") or 0)
    # Some providers leave thinking out of completion_tokens; bill the gap as output.
    billed_out = max(completion, total - prompt) if total else completion
    report["total_tokens"] = total or prompt + completion
    price = _PRICES_PER_M.get(model.strip().lower().removeprefix("models/"))
    if price:
        report["est_usd"] = round(prompt / 1e6 * price[0] + billed_out / 1e6 * price[1], 4)
    return report


def _load_profile(profile_path: Path) -> str:
    if profile_path.is_file():
        return profile_path.read_text(encoding="utf-8").strip()
    return ""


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

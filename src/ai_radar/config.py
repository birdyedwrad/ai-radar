"""Configuration loading and AI keyword matching for AI Radar."""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import re
from typing import Any

import yaml

from ai_radar.models import SourceConfig

_KNOWN_SOURCE_FIELDS = frozenset(
    {
        "id",
        "name",
        "type",
        "url",
        "section",
        "group",
        "enabled",
        "optional",
        "ai_filter",
        "min_points",
        "max_items",
        "window_hours",
        "require_date",
        "headers",
        "extra",
    }
)


@dataclass(slots=True)
class AppConfig:
    """Resolved runtime configuration for AI Radar."""

    project_root: Path
    data_dir: Path
    db_path: Path
    daily_dir: Path
    sources_path: Path
    prompt_path: Path
    window_hours: int = 48
    timezone_name: str = "Asia/Shanghai"
    max_workers: int = 8
    http_timeout: int = 20
    sources: list[SourceConfig] = field(default_factory=list)
    ai_keywords: list[str] = field(default_factory=list)
    x_provider: str = "none"
    x_api_key: str = ""
    x_list_id: str = ""
    x_handles: list[str] = field(default_factory=list)
    x_include_replies: bool = False
    x_official_enabled: bool = False
    x_official_accounts: list[dict[str, Any]] = field(default_factory=list)
    x_official_lookback_hours: int = 72
    x_official_not_community: list[str] = field(default_factory=list)
    llm_provider: str = "none"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    hf_token: str = ""


def load_dotenv(env_path: Path) -> dict[str, str]:
    """Parse a simple .env file into a key-value dict without mutating os.environ."""
    if not env_path.is_file():
        return {}

    values: dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue

        key, raw_val = line.split("=", 1)
        key = key.strip()
        if not key:
            continue

        val = raw_val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        values[key] = val

    return values


def _parse_int(raw: str, default: int) -> int:
    text = (raw or "").strip()
    if not text:
        return default
    try:
        return int(text)
    except ValueError:
        return default


def _parse_handles(raw: str) -> list[str]:
    handles: list[str] = []
    for part in (raw or "").split(","):
        cleaned = part.strip().lstrip("@").strip()
        if cleaned:
            handles.append(cleaned)
    return handles


def _build_source_config(entry: dict[str, Any]) -> SourceConfig:
    extra = dict(entry.get("extra") or {})
    for key, value in entry.items():
        if key not in _KNOWN_SOURCE_FIELDS:
            extra[key] = value

    return SourceConfig(
        id=str(entry["id"]),
        name=str(entry.get("name") or entry["id"]),
        type=str(entry["type"]),
        url=str(entry["url"]),
        section=str(entry["section"]),
        group=str(entry.get("group") or ""),
        enabled=bool(entry.get("enabled", True)),
        optional=bool(entry.get("optional", False)),
        ai_filter=bool(entry.get("ai_filter", False)),
        min_points=int(entry.get("min_points", 0) or 0),
        max_items=int(entry.get("max_items", 20) or 20),
        window_hours=(
            int(entry["window_hours"]) if entry.get("window_hours") is not None else None
        ),
        require_date=bool(entry.get("require_date", False)),
        headers={str(k): str(v) for k, v in (entry.get("headers") or {}).items()},
        extra=extra,
    )


def load_config(
    project_root: Path | None = None,
    sources_path: Path | None = None,
) -> AppConfig:
    """Load AppConfig from .env (if present), environment variables, and sources.yaml."""
    root = (project_root or Path(__file__).resolve().parents[2]).resolve()
    dotenv = load_dotenv(root / ".env")

    def get_setting(key: str, default: str = "") -> str:
        if key in os.environ:
            return os.environ[key]
        return dotenv.get(key, default)

    resolved_sources_path = (
        sources_path.resolve() if sources_path is not None else (root / "config" / "sources.yaml")
    )

    ai_keywords: list[str] = []
    sources: list[SourceConfig] = []
    x_official_cfg: dict[str, Any] = {}
    if resolved_sources_path.is_file():
        loaded = yaml.safe_load(resolved_sources_path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ValueError(f"Expected mapping in {resolved_sources_path}")
        raw_keywords = loaded.get("ai_keywords") or []
        ai_keywords = [str(kw).strip() for kw in raw_keywords if str(kw).strip()]
        raw_sources = loaded.get("sources") or []
        sources = [_build_source_config(entry) for entry in raw_sources if isinstance(entry, dict)]
        raw_official = loaded.get("x_official") or {}
        if isinstance(raw_official, dict):
            x_official_cfg = raw_official

    raw_data_dir = get_setting("RADAR_DATA_DIR", "").strip()
    if raw_data_dir:
        candidate = Path(raw_data_dir)
        data_dir = candidate if candidate.is_absolute() else (root / candidate)
    else:
        data_dir = root / "data"

    x_include_raw = get_setting("X_INCLUDE_REPLIES", "false").strip().lower()
    x_include_replies = x_include_raw in {"1", "true", "yes", "on"}

    return AppConfig(
        project_root=root,
        data_dir=data_dir,
        db_path=data_dir / "ai_radar.db",
        daily_dir=data_dir / "daily",
        sources_path=resolved_sources_path,
        prompt_path=root / "prompts" / "daily-briefing.md",
        window_hours=_parse_int(get_setting("RADAR_WINDOW_HOURS", "48"), 48),
        timezone_name=get_setting("RADAR_TIMEZONE", "Asia/Shanghai").strip() or "Asia/Shanghai",
        max_workers=max(1, _parse_int(get_setting("RADAR_MAX_WORKERS", "8"), 8)),
        http_timeout=max(1, _parse_int(get_setting("RADAR_HTTP_TIMEOUT", "20"), 20)),
        sources=sources,
        ai_keywords=ai_keywords,
        x_provider=(get_setting("X_PROVIDER", "none").strip().lower() or "none"),
        x_api_key=get_setting("X_API_KEY", "").strip(),
        x_list_id=get_setting("X_LIST_ID", "").strip(),
        x_handles=_parse_handles(get_setting("X_HANDLES", "")),
        x_include_replies=x_include_replies,
        x_official_enabled=bool(x_official_cfg.get("enabled", False))
        and get_setting("X_OFFICIAL_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"},
        x_official_accounts=[
            {"handle": str(a.get("handle", "")).lstrip("@"), "org": str(a.get("org", ""))}
            for a in (x_official_cfg.get("accounts") or [])
            if isinstance(a, dict) and a.get("handle")
        ],
        x_official_lookback_hours=int(x_official_cfg.get("lookback_hours", 72) or 72),
        x_official_not_community=[
            str(h).lstrip("@") for h in (x_official_cfg.get("not_community") or []) if str(h).strip()
        ],
        llm_provider=(get_setting("LLM_PROVIDER", "none").strip().lower() or "none"),
        llm_base_url=get_setting("LLM_BASE_URL", "").strip(),
        llm_api_key=get_setting("LLM_API_KEY", "").strip(),
        llm_model=get_setting("LLM_MODEL", "").strip(),
        hf_token=get_setting("HF_TOKEN", "").strip(),
    )


def matches_ai_keywords(text: str, keywords: list[str]) -> bool:
    """Return True if text matches any AI keyword.

    ASCII keywords require whole-word matches to prevent false positives such as
    'ai' matching 'email' or 'claude' matching 'vibe-clauded'.
    """
    if not text or not keywords:
        return False

    text_lower = text.lower()
    for raw_kw in keywords:
        kw = raw_kw.strip()
        if not kw:
            continue
        if kw.isascii():
            # Whole-word match for every ASCII keyword so that e.g. "claude" does not
            # match "vibe-clauded" and "ai" does not match "email".
            pattern = rf"(?<![A-Za-z0-9]){re.escape(kw)}(?![A-Za-z0-9])"
            if re.search(pattern, text, re.IGNORECASE):
                return True
        elif kw.lower() in text_lower:
            return True
    return False

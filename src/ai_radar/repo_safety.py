"""Heuristics to drop star-farmed / impersonation GitHub repositories and enrich trending repos.

Background: fresh repos that impersonate popular AI tools (e.g. "claude-code-cli-pro-reset")
are a known malware-distribution pattern. They typically show 200+ stars but zero forks,
zero watchers and zero issues because the stars are bought.
"""

from __future__ import annotations

import os
import re
import sys
from typing import Any
from urllib.parse import urlsplit

from ai_radar.http_client import fetch_json
from ai_radar.models import RadarItem

# Owners allowed to publish repos named after their own tools.
_OFFICIAL_OWNERS = frozenset(
    {
        "anthropics",
        "openai",
        "google",
        "google-gemini",
        "googleapis",
        "google-deepmind",
        "modelcontextprotocol",
        "getcursor",
        "cursor",
        "microsoft",
        "github",
    }
)

_TOOL_TOKENS = ("claude-code", "claudecode", "claude_code", "codex", "gemini-cli", "antigravity", "cursor")
_BAIT_TOKENS = (
    "pro",
    "free",
    "crack",
    "cracked",
    "reset",
    "download",
    "installer",
    "unlock",
    "premium",
    "keygen",
    "unlimited",
    "bypass",
)
_EXACT_TOOL_NAMES = frozenset(
    {"claude-code", "claude-code-cli", "claudecode", "codex", "codex-cli", "gemini-cli", "antigravity"}
)
_TOKEN_SPLIT_RE = re.compile(r"[-_.]+")


def suspicious_reason(
    full_name: str,
    stars: int | None,
    forks: int | None,
    blocked_owners: set[str] | frozenset[str] = frozenset(),
) -> str:
    """Return a short reason string if the repo looks star-farmed or impersonating, else ''."""
    owner, _, name = (full_name or "").partition("/")
    owner_l, name_l = owner.lower(), name.lower()

    if owner_l in {o.lower() for o in blocked_owners}:
        return "blocked owner"

    if stars is not None and forks is not None and stars >= 100 and forks == 0:
        return f"{stars} stars but 0 forks (likely star-farmed)"

    if owner_l not in _OFFICIAL_OWNERS:
        if name_l in _EXACT_TOOL_NAMES:
            return "impersonates an official tool name"
        if any(tok in name_l for tok in _TOOL_TOKENS):
            parts = set(_TOKEN_SPLIT_RE.split(name_l))
            if parts & set(_BAIT_TOKENS):
                return "tool name combined with bait words"
    return ""


def _repo_full_name_from_url(url: str) -> str:
    parts = urlsplit(url or "")
    if parts.netloc.lower() not in {"github.com", "www.github.com"}:
        return ""
    segs = [s for s in parts.path.split("/") if s]
    return f"{segs[0]}/{segs[1]}" if len(segs) >= 2 else ""


def enrich_and_filter_github_items(
    items: list[RadarItem],
    timeout: int = 20,
    blocked_owners: set[str] | frozenset[str] = frozenset(),
) -> tuple[list[RadarItem], list[str]]:
    """Fill real stars/forks/language from the GitHub API, then drop suspicious repos.

    Items whose metadata cannot be fetched keep their original data (no fabricated numbers)
    and are only checked by name heuristics. Returns (kept_items, dropped_descriptions).
    """
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    kept: list[RadarItem] = []
    dropped: list[str] = []
    api_available = True
    for item in items:
        full_name = _repo_full_name_from_url(item.url) or item.title
        extra = item.extra
        if api_available and "stars" not in extra and full_name.count("/") == 1:
            try:
                repo: Any = fetch_json(
                    f"https://api.github.com/repos/{full_name}",
                    headers=headers,
                    timeout=timeout,
                    retries=0,
                )
            except Exception as exc:  # rate limit or network: stop calling, keep data as-is
                print(f"[warn] GitHub enrich skipped after error: {exc}", file=sys.stderr)
                api_available = False
                repo = None
            if isinstance(repo, dict):
                extra["stars"] = int(repo.get("stargazers_count") or 0)
                extra["forks"] = int(repo.get("forks_count") or 0)
                lang = str(repo.get("language") or "").strip()
                if lang:
                    extra["language"] = lang

        reason = suspicious_reason(
            full_name,
            extra.get("stars"),
            extra.get("forks"),
            blocked_owners,
        )
        if reason:
            dropped.append(f"{full_name} ({reason})")
            continue
        kept.append(item)
    return kept, dropped

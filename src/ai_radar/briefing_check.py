"""Post-generation fact check: the LLM briefing may only cite links and numbers from the raw input.

- An item whose links are not all present in the raw Markdown is removed (fabricated source).
- Engagement numbers (stars / likes / comments / views) not found in the raw text are reported
  as warnings but kept, because the model may legitimately round or reformat them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re

_URL_RE = re.compile(r"https?://[^\s)\]>|`\"']+")
_MD_LINK_RE = re.compile(r"\[[^\]]*\]\((https?://[^\s)]+)\)")
_ITEM_START_RE = re.compile(r"^(?:- \*\*|\d+\.\s+\*\*)")
_SECTION_RE = re.compile(r"^#{2,3}\s")
_NUMBER_PATTERNS = (
    re.compile(r"★\s*([\d,]{2,})"),
    re.compile(r"([\d,]{2,})\s*(?:赞|likes?|pts|points|评论|comments|views|次播放|播放|星|stars?)", re.IGNORECASE),
)


@dataclass(slots=True)
class CheckReport:
    removed_items: list[str] = field(default_factory=list)
    number_warnings: list[str] = field(default_factory=list)

    def summary(self) -> str:
        parts: list[str] = []
        if self.removed_items:
            parts.append(f"删除 {len(self.removed_items)} 条出处不在原始素材里的条目")
        if self.number_warnings:
            parts.append(f"{len(self.number_warnings)} 处数字未在原始素材中找到")
        return "；".join(parts)

    def to_dict(self) -> dict[str, list[str] | str]:
        return {
            "summary": self.summary(),
            "removed_items": self.removed_items,
            "number_warnings": self.number_warnings,
        }


def _norm_url(url: str) -> str:
    u = url.strip().rstrip(".,;:!?。，；：！？）)】」")
    u = re.sub(r"^https?://(www\.)?", "", u, flags=re.IGNORECASE)
    u = u.replace("twitter.com/", "x.com/")
    return u.rstrip("/").lower()


def _known_urls(raw_text: str) -> set[str]:
    return {_norm_url(u) for u in _URL_RE.findall(raw_text)}


def _digits(text: str) -> str:
    return text.replace(",", "")


def _split_blocks(lines: list[str]) -> list[tuple[bool, list[str]]]:
    """Group lines into (is_item, lines) blocks; an item block runs until the next item/section."""
    blocks: list[tuple[bool, list[str]]] = []
    current: list[str] = []
    current_is_item = False
    for line in lines:
        stripped = line.strip()
        starts_item = bool(_ITEM_START_RE.match(stripped)) and not line.startswith((" ", "\t"))
        starts_section = bool(_SECTION_RE.match(stripped))
        if starts_item or starts_section:
            if current:
                blocks.append((current_is_item, current))
            current = [line]
            current_is_item = starts_item
        else:
            current.append(line)
    if current:
        blocks.append((current_is_item, current))
    return blocks


def check_briefing(briefing_md: str, raw_md: str) -> tuple[str, CheckReport]:
    """Return (cleaned_briefing, report)."""
    report = CheckReport()
    known = _known_urls(raw_md)
    raw_numbers = _digits(raw_md)

    out_lines: list[str] = []
    for is_item, block in _split_blocks(briefing_md.splitlines()):
        text = "\n".join(block)
        if not is_item:
            out_lines.extend(block)
            continue
        links = _MD_LINK_RE.findall(text)
        unknown = [u for u in links if _norm_url(u) not in known]
        title = block[0].strip()[:80]
        if unknown:
            report.removed_items.append(f"{title} → {unknown[0]}")
            continue
        for pattern in _NUMBER_PATTERNS:
            for num in pattern.findall(text):
                digits = _digits(num)
                if len(digits) >= 2 and digits not in raw_numbers:
                    report.number_warnings.append(f"{title}: {num}")
        out_lines.extend(block)

    cleaned = "\n".join(out_lines)
    if briefing_md.endswith("\n") and not cleaned.endswith("\n"):
        cleaned += "\n"
    return cleaned, report

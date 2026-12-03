"""Structured daily briefing ("radar document"): parse the LLM's JSON, normalize facets, fact-check.

Facets per item: uses (what the reader wants to make), models, agents. The taxonomy lives in
config/profile.yaml so the reader can change tabs and filters without touching code.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import re
from typing import Any

import yaml

from ai_radar.briefing_check import _known_urls, _norm_url, _NUMBER_PATTERNS, _digits

KINDS = ("work", "tip", "update", "opinion")

_DEFAULT_TAXONOMY: dict[str, Any] = {
    "uses": [
        {"key": "游戏", "label": "AI 游戏"},
        {"key": "动画视频", "label": "AI 动画 / 视频"},
        {"key": "3D", "label": "3D / 建模"},
        {"key": "小工具", "label": "小工具 / Skill"},
        {"key": "工作流", "label": "工作流技巧"},
        {"key": "趋势", "label": "趋势观点"},
    ],
    "models": {},
    "agents": {},
}
_USE_ALIASES = {
    "游戏": "游戏", "game": "游戏",
    "动画": "动画视频", "视频": "动画视频", "短片": "动画视频", "影视": "动画视频",
    "3d": "3D", "建模": "3D",
    "小工具": "小工具", "工具": "小工具", "skill": "小工具", "插件": "小工具", "项目": "小工具",
    "工作流": "工作流", "技巧": "工作流", "效率": "工作流", "编程": "工作流",
    "趋势": "趋势", "观点": "趋势", "行业": "趋势", "研究": "趋势",
}


@dataclass(slots=True)
class Link:
    label: str
    url: str


@dataclass(slots=True)
class RadarEntry:
    kind: str
    title: str
    summary: str = ""
    how: str = ""
    endorsement: str = ""
    why: str = ""
    source: str = ""
    uses: list[str] = field(default_factory=list)
    models: list[str] = field(default_factory=list)
    agents: list[str] = field(default_factory=list)
    links: list[Link] = field(default_factory=list)
    top: bool = False
    category: str = ""
    pipeline: list[str] = field(default_factory=list)
    platform: str = ""
    plain: str = ""     # 这是什么：plain-language, no jargon
    relevance: str = "" # 跟你有什么关系
    level: str = ""     # 入门 / 进阶 / 开发者
    ts: str = ""        # ISO UTC time of the source post (from raw data, not the model)
    score: float = 0.0  # popularity from raw engagement numbers (likes / points / stars / views)
    day: str = ""       # issue date this entry belongs to (month overview)


@dataclass(slots=True)
class AgentCard:
    agent: str
    change: str = ""
    tip: str = ""
    links: list[Link] = field(default_factory=list)


@dataclass(slots=True)
class ActionIdea:
    title: str
    use: str = ""
    direction: str = ""
    time: str = ""
    first_step: str = ""
    links: list[Link] = field(default_factory=list)


@dataclass(slots=True)
class RadarDoc:
    date: str
    overview: str = ""
    window_text: str = ""
    entries: list[RadarEntry] = field(default_factory=list)
    agent_cards: list[AgentCard] = field(default_factory=list)
    actions: list[ActionIdea] = field(default_factory=list)
    summaries: dict[str, list[str]] = field(default_factory=dict)
    routes: list[str] = field(default_factory=list)
    check_summary: str = ""
    removed: list[str] = field(default_factory=list)
    number_warnings: list[str] = field(default_factory=list)
    model: str = ""
    usage: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> RadarDoc:
        def links(v: Any) -> list[Link]:
            return [Link(str(x.get("label") or "原文"), str(x.get("url") or "")) for x in v or [] if isinstance(x, dict) and x.get("url")]

        return cls(
            date=str(d.get("date") or ""),
            overview=str(d.get("overview") or ""),
            window_text=str(d.get("window_text") or ""),
            entries=[
                RadarEntry(**{**{k: e.get(k) for k in ("kind", "title", "summary", "how", "endorsement", "why", "source") if e.get(k) is not None},
                              "uses": list(e.get("uses") or []), "models": list(e.get("models") or []),
                              "agents": list(e.get("agents") or []), "links": links(e.get("links")), "top": bool(e.get("top")),
                              "category": str(e.get("category") or ""), "pipeline": [str(x) for x in e.get("pipeline") or [] if x],
                              "platform": str(e.get("platform") or ""), "ts": str(e.get("ts") or ""),
                              "score": float(e.get("score") or 0), "day": str(e.get("day") or ""),
                              "plain": str(e.get("plain") or ""), "relevance": str(e.get("relevance") or ""),
                              "level": str(e.get("level") or "")})
                for e in d.get("entries") or [] if isinstance(e, dict) and e.get("title")
            ],
            agent_cards=[AgentCard(str(c.get("agent") or ""), str(c.get("change") or ""), str(c.get("tip") or ""), links(c.get("links")))
                         for c in d.get("agent_cards") or [] if isinstance(c, dict) and c.get("agent")],
            actions=[ActionIdea(str(a.get("title") or ""), str(a.get("use") or ""), str(a.get("direction") or ""),
                                str(a.get("time") or ""), str(a.get("first_step") or ""), links(a.get("links")))
                     for a in d.get("actions") or [] if isinstance(a, dict) and a.get("title")],
            summaries={str(k): [str(x) for x in v or [] if x] for k, v in (d.get("summaries") or {}).items() if isinstance(v, list)},
            routes=[str(x) for x in d.get("routes") or [] if x],
            check_summary=str(d.get("check_summary") or ""),
            removed=list(d.get("removed") or []),
            number_warnings=list(d.get("number_warnings") or []),
            model=str(d.get("model") or ""),
            usage=dict(d.get("usage") or {}) if isinstance(d.get("usage"), dict) else {},
        )


READ_CHARS_PER_MIN = 400  # 中文浏览速度，按字数估算阅读时长


def reading_minutes(doc: RadarDoc) -> int:
    """Estimated minutes to read one day's page: visible text of entries, agent cards and actions."""
    fields = ("title", "summary", "how", "endorsement", "why", "plain", "relevance")
    chars = len(doc.overview)
    chars += sum(len(getattr(e, f, "") or "") for e in doc.entries for f in fields)
    chars += sum(len(c.change) + len(c.tip) for c in doc.agent_cards)
    chars += sum(len(a.title) + len(a.direction) + len(a.first_step) for a in doc.actions)
    return max(3, min(60, round(chars / READ_CHARS_PER_MIN)))


def load_taxonomy(profile_path: Path) -> dict[str, Any]:
    tax = dict(_DEFAULT_TAXONOMY)
    if profile_path.is_file():
        try:
            loaded = yaml.safe_load(profile_path.read_text(encoding="utf-8")) or {}
            user_tax = loaded.get("taxonomy") or {}
            if isinstance(user_tax, dict):
                tax.update({k: v for k, v in user_tax.items() if v})
        except yaml.YAMLError:
            pass
    return tax


def _canon(value: str, families: dict[str, list[str]]) -> str:
    low = value.lower().strip()
    for name, aliases in families.items():
        if low == name.lower() or any(str(a).lower() in low for a in aliases or []):
            return name
    return ""


_PLATFORMS = (
    ("x.com/", "X"), ("twitter.com/", "X"), ("youtube.com/", "YouTube"), ("youtu.be/", "YouTube"),
    ("github.com/", "GitHub"), ("news.ycombinator.com", "HN"), ("bilibili.com", "B站"),
    ("huggingface.co/", "Hugging Face"), ("producthunt.com", "Product Hunt"), ("taptap.cn", "TapTap"),
)
WORK_CATEGORIES = ("游戏", "动画视频", "3D", "工具应用", "其他")
_CATEGORY_ALIASES = (
    ("游戏", "游戏"), ("game", "游戏"), ("动画", "动画视频"), ("视频", "动画视频"), ("短片", "动画视频"),
    ("3d", "3D"), ("建模", "3D"), ("工具", "工具应用"), ("应用", "工具应用"), ("插件", "工具应用"),
    ("skill", "工具应用"), ("app", "工具应用"),
)


def platform_of(url: str) -> str:
    """Source platform from the link domain (deterministic, never left to the model)."""
    low = (url or "").lower()
    for needle, name in _PLATFORMS:
        if needle in low:
            return name
    return "网站"


def _work_category(raw: str) -> str:
    low = (raw or "").lower().strip()
    if not low:
        return "其他"
    for alias, canon in _CATEGORY_ALIASES:
        if alias in low:
            return canon
    # Let the model open a new category when it is short and specific (e.g. 音乐).
    return raw.strip() if len(raw.strip()) <= 6 else "其他"


LEVELS = ("入门", "进阶", "开发者")
_DEV_HINTS = ("api", "sdk", "changelog", "release", "cli ", "参数", "接口", "版本", "端点", "endpoint")


def _level_of(e: "RadarEntry") -> str:
    """Model's level if valid; otherwise a conservative default by kind / platform."""
    if e.level in LEVELS:
        return e.level
    text = f"{e.title} {e.summary}".lower()
    if e.kind == "update" or (e.platform in ("GitHub", "HN") and e.kind != "work") or any(h in text for h in _DEV_HINTS):
        return "开发者"
    if e.kind == "tip":
        return "进阶"
    return "入门"


def load_glossary(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError:
        return {}
    return {str(k): str(v) for k, v in data.items() if k and v}


def normalize_facets(doc: RadarDoc, taxonomy: dict[str, Any]) -> None:
    """Map free-form use/model/agent strings to the taxonomy's filter keys (dedup, keep order)."""
    use_keys = [u["key"] for u in taxonomy.get("uses") or []]
    models = taxonomy.get("models") or {}
    agents = taxonomy.get("agents") or {}

    def uses_of(values: list[str]) -> list[str]:
        out: list[str] = []
        for v in values:
            key = v if v in use_keys else next((c for a, c in _USE_ALIASES.items() if a in v.lower()), "")
            if key and key in use_keys and key not in out:
                out.append(key)
        return out

    def fam(values: list[str], families: dict[str, list[str]]) -> list[str]:
        out: list[str] = []
        for v in values:
            c = _canon(str(v), families)
            if c and c not in out:
                out.append(c)
        return out

    for e in doc.entries:
        e.platform = platform_of(e.links[0].url) if e.links else "网站"
        e.level = _level_of(e)
        if e.kind == "work":
            e.category = _work_category(e.category)
        e.uses = uses_of([str(u) for u in e.uses]) or (["工作流"] if e.kind in ("tip", "update") else ["趋势"])
        e.models = fam(e.models, models)
        e.agents = fam(e.agents, agents)
    for a in doc.actions:
        a.use = (uses_of([a.use]) or [""])[0]
    # Exactly three "read first" picks: keep the model's choice, fill with works then tips.
    tops = [e for e in doc.entries if e.top][:3]
    for e in doc.entries:
        e.top = e in tops
    for e in sorted(doc.entries, key=lambda x: {"work": 0, "tip": 1, "update": 2}.get(x.kind, 3)):
        if sum(x.top for x in doc.entries) >= 3:
            break
        e.top = True
    for c in doc.agent_cards:
        c.agent = _canon(c.agent, agents) or c.agent


_JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


def parse_llm_json(text: str, date: str) -> RadarDoc:
    """Parse the model's JSON (tolerates ```json fences and leading prose)."""
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned[cleaned.find("{") :]
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        m = _JSON_BLOCK_RE.search(cleaned)
        if not m:
            raise ValueError("LLM output is not JSON")
        data = json.loads(m.group(0))
    if not isinstance(data, dict):
        raise ValueError("LLM JSON must be an object")
    data.setdefault("date", date)
    doc = RadarDoc.from_dict(data)
    for e in doc.entries:
        if e.kind not in KINDS:
            e.kind = "tip"
    return doc


_RAW_ITEM_RE = re.compile(r"^- \*\*\[.*\]\((https?://[^\s)]+)\)\*\*\s*$")
_ENDORSE_RE = re.compile(r"官方点名: (@[A-Za-z0-9_]+)（([^）]+)）")


def _raw_endorsements(raw_md: str) -> dict[str, list[tuple[str, str, bool]]]:
    """URL -> [(official, kind, has_comment)] parsed from the raw Markdown's endorsement lines."""
    out: dict[str, list[tuple[str, str, bool]]] = {}
    current = ""
    for line in raw_md.splitlines():
        m = _RAW_ITEM_RE.match(line.strip())
        if m:
            current = _norm_url(m.group(1))
            continue
        if current and line.startswith("  - ") and "官方点名:" in line:
            e = _ENDORSE_RE.search(line)
            if e:
                out.setdefault(current, []).append((e.group(1), e.group(2), "官方原话:" in line))
    return out


def enforce_endorsements(doc: RadarDoc, raw_md: str) -> None:
    """Officials that endorsed without a comment get a fixed sentence; the model may not invent one."""
    raw = _raw_endorsements(raw_md)
    for e in doc.entries:
        found = next((raw[_norm_url(lk.url)] for lk in e.links if _norm_url(lk.url) in raw), None)
        if not found:
            continue
        if not any(has_comment for _, _, has_comment in found):
            names = "、".join(dict.fromkeys(by for by, _, _ in found))
            kinds = "、".join(dict.fromkeys(kind for _, kind, _ in found))
            e.endorsement = f"{names} {kinds}，未附评论。"


def check_radar(doc: RadarDoc, raw_md: str) -> RadarDoc:
    """Drop entries / cards / actions whose links are not in the raw input; flag unmatched numbers."""
    known = _known_urls(raw_md)
    raw_numbers = _digits(raw_md)

    def ok_links(links: list[Link]) -> bool:
        return all(_norm_url(lk.url) in known for lk in links)

    kept: list[RadarEntry] = []
    for e in doc.entries:
        if not e.links or not ok_links(e.links):
            doc.removed.append(f"{e.title[:60]} → {(e.links[0].url if e.links else '无链接')}")
            continue
        text = " ".join((e.title, e.summary, e.how))
        for pattern in _NUMBER_PATTERNS:
            for num in pattern.findall(text):
                if len(_digits(num)) >= 2 and _digits(num) not in raw_numbers:
                    doc.number_warnings.append(f"{e.title[:40]}: {num}")
        kept.append(e)
    doc.entries = kept
    enforce_endorsements(doc, raw_md)
    doc.agent_cards = [c for c in doc.agent_cards if ok_links(c.links)]
    for a in doc.actions:
        a.links = [lk for lk in a.links if _norm_url(lk.url) in known]
    parts = []
    if doc.removed:
        parts.append(f"删除 {len(doc.removed)} 条出处不在原始素材里的条目")
    if doc.number_warnings:
        parts.append(f"{len(doc.number_warnings)} 处数字未在原始素材中找到")
    doc.check_summary = "；".join(parts) or "出处与数字均能在原始素材中找到"
    return doc


_KIND_LABEL = {"work": "作品", "tip": "技巧", "update": "更新", "opinion": "观点"}


def to_markdown(doc: RadarDoc) -> str:
    """Readable Markdown export (for desktop reading / archives); the web page uses the JSON."""
    lines = [f"**早报日期：{doc.date}｜{doc.window_text}｜今日总览：{doc.overview}**", ""]
    for kind, title in (("work", "作品墙"), ("tip", "技巧"), ("update", "更新"), ("opinion", "观点")):
        group = [e for e in doc.entries if e.kind == kind]
        if not group:
            continue
        lines += [f"## {title}", ""]
        for e in group:
            facets = " · ".join(e.uses + e.models + e.agents)
            lines.append(f"- **[{e.source} · {facets}] {e.title}**")
            for label, val in (("内容", e.summary), ("怎么做的", e.how), ("官方怎么说", e.endorsement), ("为什么推给你", e.why)):
                if val:
                    lines.append(f"  - **{label}**：{val}")
            if e.links:
                lines.append("  - " + " ".join(f"[{lk.label}]({lk.url})" for lk in e.links))
        lines.append("")
    if doc.agent_cards:
        lines += ["## Agent 工具动态", ""]
        for c in doc.agent_cards:
            lines.append(f"- **{c.agent}**：{c.change}" + (f"；技巧：{c.tip}" if c.tip else "")
                         + (" " + " ".join(f"[{lk.label}]({lk.url})" for lk in c.links) if c.links else ""))
        lines.append("")
    if doc.actions:
        lines += ["## 我能怎么用", ""]
        for i, a in enumerate(doc.actions, 1):
            lines.append(f"{i}. **{a.title}**（{a.direction}；{a.time}）")
            if a.first_step:
                lines.append(f"   - **第一步**：{a.first_step}")
        lines.append("")
    lines.append(f"> 自动核验：{doc.check_summary}")
    return "\n".join(lines) + "\n"


_GROUP_CATEGORY = (
    ("TapTap", "游戏"), ("公开赛", "游戏"), ("Product Hunt", "工具应用"), ("Hugging Face", "工具应用"),
)


def backfill_works(doc: RadarDoc, raw_md: str, target: int = 8) -> int:
    """Make sure the work wall represents every showcase source and has at least `target` works.

    1. Each showcase group (HF Spaces, Product Hunt, TapTap, Bilibili contest) not yet on the wall
       gets its top raw item.
    2. If still below target, take more official community picks (in raw order = most endorsed first).
    Back-filled entries use the raw title and summary verbatim (no model rewriting). Returns count added.
    """
    from ai_radar.html_renderer import parse_raw_markdown_items  # local import avoids a cycle

    used = {_norm_url(lk.url) for e in doc.entries for lk in e.links}
    showcase: dict[str, list[Any]] = {}
    picks: list[Any] = []
    for it in parse_raw_markdown_items(raw_md):
        if _norm_url(it.url) in used:
            continue
        if it.category == "showcase":
            showcase.setdefault(it.group, []).append(it)
        elif it.category == "official" and it.group == "官方点名的社区作品":
            picks.append(it)

    represented = {e.source for e in doc.entries if e.kind == "work"} | {
        platform_of(lk.url) for e in doc.entries if e.kind == "work" for lk in e.links[:1]
    }

    def add(it: Any, group: str) -> None:
        category = next((c for g, c in _GROUP_CATEGORY if g in group), "其他")
        doc.entries.append(
            RadarEntry(
                kind="work",
                title=it.title[:60],
                summary=(it.summary or "")[:160],
                source=group,
                category=category,
                platform=platform_of(it.url),
                uses=["游戏"] if category == "游戏" else ["小工具"],
                links=[Link("作品", it.url)],
                level="入门",
            )
        )

    added = 0
    for group, items in showcase.items():
        if items and group not in represented and platform_of(items[0].url) not in represented:
            add(items[0], group)
            added += 1
    while picks and sum(1 for e in doc.entries if e.kind == "work") < target:
        add(picks.pop(0), "官方点名的社区作品")
        added += 1
    return added


_META_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) UTC")
_NUM = r"(\d[\d,]*)"
_SCORE_PATTERNS = (
    (re.compile(_NUM + r" likes"), 1.0),
    (re.compile(_NUM + r" pts"), 3.0),
    (re.compile(r"★ " + _NUM), 0.05),
    (re.compile(_NUM + r" views"), 0.0005),
)


def _raw_meta(raw_md: str) -> dict[str, tuple[str, float]]:
    """URL -> (ISO UTC time, popularity score) from the raw Markdown meta lines."""
    out: dict[str, tuple[str, float]] = {}
    current = ""
    for line in raw_md.splitlines():
        m = _RAW_ITEM_RE.match(line.strip())
        if m:
            current = _norm_url(m.group(1))
            out.setdefault(current, ("", 0.0))
            continue
        if current and line.startswith("  - ") and current in out and not out[current][0]:
            d = _META_DATE_RE.search(line)
            score = 0.0
            for pat, weight in _SCORE_PATTERNS:
                for num in pat.findall(line):
                    digits = num.replace(",", "")
                    if digits:
                        score += float(digits) * weight
            if d or score:
                out[current] = (f"{d.group(1)}T{d.group(2)}:00+00:00" if d else "", score)
    return out


def attach_meta(doc: RadarDoc, raw_md: str) -> None:
    """Give every entry its source time and popularity, so pages can sort by time or heat."""
    meta = _raw_meta(raw_md)
    for e in doc.entries:
        for lk in e.links:
            hit = meta.get(_norm_url(lk.url))
            if hit:
                e.ts = e.ts or hit[0]
                e.score = max(e.score, hit[1])
                if e.ts:
                    break

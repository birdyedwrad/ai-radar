"""Places where people show AI-made things you can try: Hugging Face trending Spaces,
TapTap Maker (AI-made games + its daily changelog), Bilibili AI creation contest page.

All endpoints are public and need no login. TapTap / Bilibili ones are undocumented
front-end endpoints, so their sources are marked optional in sources.yaml.
"""

from __future__ import annotations

from datetime import datetime, timezone
import re
import time
from typing import Any
from urllib.parse import urlencode

from ai_radar.config import AppConfig
from ai_radar.http_client import fetch_json, fetch_text
from ai_radar.models import RadarItem, SourceConfig, canonicalize_url, make_item_key, parse_datetime, strip_html

_BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)


def _item(source: SourceConfig, url: str, title: str, *, summary: str = "", published: datetime | None = None,
          author: str = "", extra: dict[str, Any] | None = None, tags: list[str] | None = None) -> RadarItem:
    canonical = canonicalize_url(url)
    return RadarItem(
        item_key=make_item_key(canonical, f"{source.id}:{title}"),
        canonical_url=canonical,
        source_id=source.id,
        source_name=source.name,
        section=source.section,
        group=source.group,
        title=title,
        url=url,
        published_at=published,
        summary=summary,
        author=author,
        tags=tags or [],
        extra=extra or {},
    )


# ---------------------------------------------------------------- Hugging Face

def fetch_hf_spaces(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    limit = int((source.extra or {}).get("limit") or 30)
    min_likes = int(source.min_points or 0)
    data = fetch_json(
        f"https://huggingface.co/api/spaces?{urlencode({'sort': 'trendingScore', 'limit': limit, 'full': 'true'})}",
        timeout=config.http_timeout,
    )
    items: list[RadarItem] = []
    for sp in data if isinstance(data, list) else []:
        sid = str(sp.get("id") or "")
        likes = int(sp.get("likes") or 0)
        if not sid or likes < min_likes:
            continue
        card = sp.get("cardData") or {}
        title = str(card.get("title") or sid.split("/")[-1])
        desc = str(card.get("short_description") or "")
        tags = [t for t in (sp.get("tags") or []) if isinstance(t, str) and not t.startswith("region:")][:5]
        items.append(
            _item(
                source,
                f"https://huggingface.co/spaces/{sid}",
                f"{title} ({sid})",
                summary=desc,
                # Trending is about now; use last modification so the window filter keeps active Spaces.
                published=parse_datetime(sp.get("lastModified") or sp.get("createdAt")),
                author=sid.split("/")[0],
                extra={"likes": likes, "trending": sp.get("trendingScore"), "sdk": sp.get("sdk")},
                tags=tags,
            )
        )
    return items


# ---------------------------------------------------------------- TapTap Maker

def fetch_taptap_maker(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    """Showcase games (AI-made, playable in browser) + daily changelog entries."""
    mode = str((source.extra or {}).get("mode") or "showcase")
    if mode == "updates":
        payload = fetch_json("https://maker.taptap.cn/api/v1/help-updates", timeout=config.http_timeout)
        data = payload.get("data", payload) if isinstance(payload, dict) else {}
        items = []
        for log in data.get("updateLogs") or []:
            day = str(log.get("releaseDate") or "")
            content = [str(c) for c in log.get("contentList") or [] if c]
            if not day or not content:
                continue
            items.append(
                _item(
                    source,
                    f"https://maker.taptap.cn/help/updates#{day}",
                    f"TapTap 制造 {log.get('version') or day}",
                    summary="；".join(content)[:500],
                    published=parse_datetime(day),
                )
            )
        return items

    payload = fetch_json("https://maker.taptap.cn/api/v1/home-config", timeout=config.http_timeout)
    data = payload.get("data", payload) if isinstance(payload, dict) else {}
    items = []
    for g in data.get("showcaseGames") or []:
        title = str(g.get("title") or "").strip()
        url = str(g.get("taptapUrl") or g.get("gameUrl") or "").split("?")[0]
        if not title or not url:
            continue
        extra: dict[str, Any] = {}
        if g.get("coverUrl"):
            extra["thumbnail_url"] = str(g["coverUrl"])
        if g.get("gameUrl"):
            extra["play_url"] = str(g["gameUrl"])
        items.append(
            _item(source, url, f"《{title}》（TapTap 制造官方精选 AI 游戏）",
                  summary="TapTap 官方精选的、用 TapTap 制造（AI 做游戏工具）做出的游戏，网页可直接试玩。",
                  extra=extra, tags=["taptap", "ai-game"])
        )
    return items


# ---------------------------------------------------------------- Bilibili contest page

_BV_RE = re.compile(r"BV[0-9A-Za-z]{10}")
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.S)
_PUBDATE_RE = re.compile(r'"pubdate"\s*:\s*(\d{9,11})')


def fetch_bilibili_contest(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    """Featured videos on the Bilibili AI creation contest page (static HTML, not api.bilibili.com)."""
    headers = {"User-Agent": _BROWSER_UA, "Referer": "https://www.bilibili.com/"}
    page = fetch_text(source.url, headers=headers, timeout=config.http_timeout, retries=0)
    if "验证码" in page[:2000]:
        raise RuntimeError("bilibili returned a captcha page")
    bvids = list(dict.fromkeys(_BV_RE.findall(page)))[: int((source.extra or {}).get("max_videos") or 10)]
    items: list[RadarItem] = []
    for i, bv in enumerate(bvids):
        if i:
            time.sleep(2)
        url = f"https://www.bilibili.com/video/{bv}"
        try:
            html = fetch_text(url, headers=headers, timeout=config.http_timeout, retries=0)
        except Exception:
            continue
        m = _TITLE_RE.search(html)
        title = strip_html(m.group(1), max_len=200).replace("_哔哩哔哩_bilibili", "").strip() if m else ""
        if not title or "验证码" in title:
            continue
        pd = _PUBDATE_RE.search(html)
        published = datetime.fromtimestamp(int(pd.group(1)), tz=timezone.utc) if pd else None
        items.append(_item(source, url, title, summary="B站 AI 创造公开赛官方活动页精选作品。",
                           published=published, tags=["bilibili", "ai-contest"]))
    return items


def fetch(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    kind = str((source.extra or {}).get("kind") or "")
    if kind == "hf_spaces":
        return fetch_hf_spaces(source, config)
    if kind == "taptap_maker":
        return fetch_taptap_maker(source, config)
    if kind == "bilibili_contest":
        return fetch_bilibili_contest(source, config)
    raise ValueError(f"Unknown showcase kind: {kind!r}")


__all__ = ["fetch"]

"""Bilibili uploader videos via the public medialist endpoint (no login, no cookies, no WBI signing).

One request per uploader per run, spaced a few seconds apart. Risk-control responses
(-352 / -412 / -799) skip that uploader instead of retrying. The endpoint is undocumented,
so the source is marked optional and failures never break the whole run.
"""

from __future__ import annotations

import sys
import time
from typing import Any
from urllib.parse import urlencode

from ai_radar.config import AppConfig
from ai_radar.http_client import fetch_json
from ai_radar.models import (
    RadarItem,
    SourceConfig,
    canonicalize_url,
    make_item_key,
    parse_datetime,
    strip_html,
    strip_sponsor_text,
)

_ENDPOINT = "https://api.bilibili.com/x/v2/medialist/resource/list"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
    ),
    "Referer": "https://www.bilibili.com/",
    "Accept": "application/json",
}
_RISK_CODES = {-352, -412, -799}


def _uploader_videos(uid: str, per_uploader: int, timeout: int) -> list[dict[str, Any]]:
    params = urlencode(
        {
            "type": 1,
            "biz_id": uid,
            "ps": per_uploader,
            "desc": "true",
            "sort_field": 1,
            "mobi_app": "web",
            "direction": "false",
            "tid": 0,
            "with_current": "false",
            "otype": 2,
            "oid": "",
        }
    )
    payload = fetch_json(f"{_ENDPOINT}?{params}", headers=_HEADERS, timeout=timeout, retries=0)
    if not isinstance(payload, dict):
        return []
    code = int(payload.get("code") or 0)
    if code in _RISK_CODES:
        raise RuntimeError(f"bilibili risk control code {code}")
    if code != 0:
        raise RuntimeError(f"bilibili error {code}: {payload.get('message')}")
    data = payload.get("data") or {}
    media = data.get("media_list") if isinstance(data, dict) else None
    return [m for m in (media or []) if isinstance(m, dict)]


def fetch(source: SourceConfig, config: AppConfig) -> list[RadarItem]:
    extra_cfg = source.extra or {}
    uploaders = [u for u in (extra_cfg.get("uploaders") or []) if isinstance(u, dict) and u.get("uid")]
    per_uploader = int(extra_cfg.get("per_uploader") or 5)
    raw_delay = extra_cfg.get("delay_seconds")
    delay = float(raw_delay) if raw_delay is not None else 3.0

    items: list[RadarItem] = []
    failures: list[str] = []
    for idx, up in enumerate(uploaders):
        if idx:
            time.sleep(delay)
        uid = str(up["uid"])
        name = str(up.get("name") or uid)
        topic = str(up.get("topic") or "")
        try:
            videos = _uploader_videos(uid, per_uploader, config.http_timeout)
        except Exception as exc:
            failures.append(f"{name}: {exc}")
            continue
        for v in videos:
            bvid = str(v.get("bv_id") or "").strip()
            title = strip_html(str(v.get("title") or ""), max_len=200)
            if not bvid or not title:
                continue
            url = f"https://www.bilibili.com/video/{bvid}"
            canonical = canonicalize_url(url)
            intro = strip_sponsor_text(strip_html(str(v.get("intro") or ""), max_len=0))
            cnt = v.get("cnt_info") if isinstance(v.get("cnt_info"), dict) else {}
            extra: dict[str, Any] = {"bvid": bvid, "uid": uid}
            if isinstance(cnt.get("play"), int):
                extra["views"] = cnt["play"]
            if isinstance(v.get("duration"), int) and v["duration"] > 0:
                extra["duration_seconds"] = v["duration"]
            cover = str(v.get("cover") or "")
            if cover:
                extra["thumbnail_url"] = cover.replace("http://", "https://", 1)
            items.append(
                RadarItem(
                    item_key=make_item_key(canonical, f"bilibili:{bvid}"),
                    canonical_url=canonical,
                    source_id=source.id,
                    source_name=source.name,
                    section=source.section,
                    group=name,
                    title=title,
                    url=url,
                    published_at=parse_datetime(v.get("pubtime")),
                    summary=strip_html(intro, max_len=300),
                    author=name,
                    tags=[t for t in ("bilibili", topic) if t],
                    extra=extra,
                )
            )

    if failures:
        print(f"[warn] bilibili: {'; '.join(failures)}", file=sys.stderr)
        if not items:
            raise RuntimeError("; ".join(failures))
    return items

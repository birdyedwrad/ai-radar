"""Tier 2 X/Twitter providers (disabled by default; no scraping or session hijacking)."""

from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone
from typing import Any
import urllib.error
from urllib.parse import quote, urlencode

from ai_radar.config import AppConfig
from ai_radar.http_client import fetch_json
from ai_radar.models import (
    RadarItem,
    SourceRunResult,
    canonicalize_url,
    make_item_key,
    parse_datetime,
    strip_html,
)
from ai_radar.storage import RadarStorage

_TWITTERAPI_IO_LIST_URL = "https://api.twitterapi.io/twitter/list/tweets"
_SOCIALDATA_SEARCH_URL = "https://api.socialdata.tools/twitter/search"
_SOCIALDATA_TWEET_URL = "https://api.socialdata.tools/twitter/tweets/{tweet_id}"

_STATE_KEY_TWITTERAPI_IO = "x:twitterapi_io:since_time"
_STATE_KEY_SOCIALDATA = "x:socialdata:since_time"
_MAX_PAGES = 5
_SOCIALDATA_BATCH_SIZE = 8


def fetch_x_items(
    config: AppConfig,
    storage: RadarStorage,
) -> tuple[list[RadarItem], SourceRunResult]:
    """Fetch X items via configured Tier 2 provider, or no-op when disabled."""
    provider = (config.x_provider or "none").strip().lower()
    if provider in ("", "none", "off", "false"):
        return (
            [],
            SourceRunResult(
                source_id="x_provider",
                source_name="X (Tier 2)",
                section="x",
                status="disabled",
            ),
        )

    started = time.monotonic()
    try:
        if provider == "twitterapi_io":
            items, result = _fetch_twitterapi_io(config, storage)
        elif provider == "socialdata":
            items, result = _fetch_socialdata(config, storage)
        else:
            items = []
            result = SourceRunResult(
                source_id="x_provider",
                source_name=f"X ({provider})",
                section="x",
                status="warn",
                error=f"Unsupported X_PROVIDER: {config.x_provider}",
            )
    except Exception as exc:
        elapsed_ms = int((time.monotonic() - started) * 1000)
        return (
            [],
            SourceRunResult(
                source_id="x_provider",
                source_name=f"X ({provider})",
                section="x",
                status="error",
                elapsed_ms=elapsed_ms,
                error=str(exc),
            ),
        )

    result.elapsed_ms = int((time.monotonic() - started) * 1000)
    return items, result


def _default_since_epoch(window_hours: int) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=max(1, window_hours))
    return int(cutoff.timestamp())


def _safe_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _extract_handle(tweet: dict[str, Any]) -> str:
    for owner_key in ("author", "user", "core"):
        owner = tweet.get(owner_key)
        if isinstance(owner, dict):
            for field in ("userName", "username", "screen_name", "handle"):
                val = owner.get(field)
                if isinstance(val, str) and val.strip():
                    return val.strip().lstrip("@")
            legacy = owner.get("legacy")
            if isinstance(legacy, dict):
                val = legacy.get("screen_name")
                if isinstance(val, str) and val.strip():
                    return val.strip().lstrip("@")
    for field in ("author_username", "screen_name", "username"):
        val = tweet.get(field)
        if isinstance(val, str) and val.strip():
            return val.strip().lstrip("@")
    return ""


def _extract_tweet_id(tweet: dict[str, Any]) -> str:
    for key in ("id_str", "id", "rest_id", "tweet_id"):
        val = tweet.get(key)
        if val is not None and str(val).strip():
            return str(val).strip()
    return ""


def _extract_tweet_text(tweet: dict[str, Any]) -> str:
    for key in ("full_text", "text", "note_tweet_text"):
        val = tweet.get(key)
        if isinstance(val, str) and val.strip():
            return strip_html(val, max_len=1000)
    note = tweet.get("note_tweet")
    if isinstance(note, dict):
        text = note.get("text")
        if isinstance(text, str) and text.strip():
            return strip_html(text, max_len=1000)
    return ""


def _extract_tweet_url(tweet: dict[str, Any], handle: str, tweet_id: str) -> str:
    for key in ("url", "twitterUrl", "permalink"):
        val = tweet.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    if handle and tweet_id:
        return f"https://x.com/{handle}/status/{tweet_id}"
    if tweet_id:
        return f"https://x.com/i/status/{tweet_id}"
    return ""


def _extract_media_urls(tweet: dict[str, Any]) -> list[str]:
    urls: list[str] = []
    seen: set[str] = set()

    def _add(candidate: Any) -> None:
        if isinstance(candidate, str):
            cleaned = candidate.strip()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                urls.append(cleaned)

    def _scan_media_list(items: Any) -> None:
        if not isinstance(items, list):
            return
        for media in items:
            if not isinstance(media, dict):
                continue
            video_info = media.get("video_info") or media.get("videoInfo")
            if isinstance(video_info, dict) and isinstance(video_info.get("variants"), list):
                mp4s = [
                    v
                    for v in video_info["variants"]
                    if isinstance(v, dict)
                    and "mp4" in str(v.get("content_type", "")).lower()
                    and v.get("url")
                ]
                if mp4s:
                    best = max(mp4s, key=lambda v: int(v.get("bitrate") or 0))
                    _add(best.get("url"))
            for field in ("media_url_https", "media_url", "url", "expanded_url"):
                _add(media.get(field))

    for container_key in ("extendedEntities", "extended_entities", "entities"):
        container = tweet.get(container_key)
        if isinstance(container, dict):
            _scan_media_list(container.get("media"))

    _scan_media_list(tweet.get("media"))
    attachments = tweet.get("attachments")
    if isinstance(attachments, dict):
        _scan_media_list(attachments.get("media"))

    return urls


def _extract_nested_tweet(
    tweet: dict[str, Any],
    keys: tuple[str, ...],
) -> dict[str, Any] | None:
    for key in keys:
        val = tweet.get(key)
        if isinstance(val, dict) and (_extract_tweet_text(val) or _extract_tweet_id(val)):
            return val
    return None


def _summarize_nested(prefix: str, nested: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    handle = _extract_handle(nested)
    text = _extract_tweet_text(nested)
    tid = _extract_tweet_id(nested)
    url = _extract_tweet_url(nested, handle, tid)
    who = f"@{handle}" if handle else "unknown"
    snippet = strip_html(text, max_len=240)
    formatted = f"[{prefix} {who}] {snippet}" if snippet else f"[{prefix} {who}]"
    payload = {
        "id": tid,
        "author": who,
        "text": text,
        "url": url,
    }
    return formatted, payload


def _build_title(handle: str, text: str) -> str:
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    short = first_line or text or "(no text)"
    if len(short) > 100:
        short = short[:99].rstrip() + "…"
    return f"@{handle}: {short}" if handle else short


def _tweet_to_item(
    tweet: dict[str, Any],
    provider_tag: str,
    parent_override: dict[str, Any] | None = None,
) -> RadarItem | None:
    tweet_id = _extract_tweet_id(tweet)
    handle = _extract_handle(tweet)
    text = _extract_tweet_text(tweet)
    url = _extract_tweet_url(tweet, handle, tweet_id)
    if not url and not text:
        return None

    published_at = parse_datetime(
        tweet.get("createdAt") or tweet.get("created_at") or tweet.get("tweet_created_at")
    )
    parent = parent_override or _extract_nested_tweet(
        tweet,
        ("parentTweet", "inReplyToTweet", "in_reply_to_tweet", "replyToTweet", "replied_to_tweet"),
    )
    quoted = _extract_nested_tweet(
        tweet,
        ("quoted_tweet", "quotedTweet", "quoted_status"),
    )
    retweeted = (
        _extract_nested_tweet(tweet, ("retweeted_tweet", "retweetedTweet", "retweeted_status"))
        if tweet.get("isRetweet") or tweet.get("retweeted_tweet") or tweet.get("retweeted_status")
        else None
    )
    media_urls = _extract_media_urls(tweet)

    summary_parts: list[str] = []
    if text and not retweeted:
        summary_parts.append(text)

    extra: dict[str, Any] = {
        "provider": provider_tag,
        "tweet_id": tweet_id,
    }
    for out_key, candidates in (
        ("likes", ("likeCount", "favorite_count", "likes")),
        ("retweets", ("retweetCount", "retweet_count", "retweets")),
        ("replies", ("replyCount", "reply_count", "replies")),
        ("bookmarks", ("bookmarkCount", "bookmark_count", "bookmarks")),
        ("views", ("viewCount", "views")),
    ):
        for cand in candidates:
            val = _safe_int(tweet.get(cand))
            if val is not None and val >= 0:
                extra[out_key] = val
                break
    tags = ["x", provider_tag]

    in_reply_to_id = str(
        tweet.get("inReplyToId")
        or tweet.get("in_reply_to_status_id_str")
        or tweet.get("in_reply_to_status_id")
        or ""
    ).strip()
    if in_reply_to_id:
        extra["in_reply_to_status_id"] = in_reply_to_id

    if parent:
        parent_line, parent_payload = _summarize_nested("回复", parent)
        summary_parts.append(parent_line)
        extra["parent_tweet"] = parent_payload
        tags.append("reply")

    if retweeted:
        rt_line, rt_payload = _summarize_nested("转发", retweeted)
        summary_parts.append(rt_line)
        extra["retweeted_tweet"] = rt_payload
        tags.append("retweet")
        # Rank by the original post's engagement, not the retweet shell.
        for out_key, key in (("likes", "likeCount"), ("retweets", "retweetCount"), ("bookmarks", "bookmarkCount")):
            val = _safe_int(retweeted.get(key))
            if val is not None:
                extra[out_key] = val

    if quoted:
        quoted_line, quoted_payload = _summarize_nested("引用", quoted)
        summary_parts.append(quoted_line)
        extra["quoted_tweet"] = quoted_payload
        tags.append("quote")

    if media_urls:
        extra["media_urls"] = media_urls
        summary_parts.append("媒体: " + " | ".join(media_urls[:3]))
        tags.append("media")

    canonical = canonicalize_url(url) if url else ""
    item_key = make_item_key(canonical, f"{provider_tag}:{tweet_id or text[:80]}")

    return RadarItem(
        item_key=item_key,
        canonical_url=canonical,
        source_id=f"x_{provider_tag}",
        source_name=f"X ({provider_tag})",
        section="x",
        group=f"@{handle}" if handle else "X List",
        title=(
            f"@{handle} 转发 {rt_payload['author']}: {_build_title('', _extract_tweet_text(retweeted))}"
            if retweeted
            else _build_title(handle, text)
        ),
        url=url,
        published_at=published_at,
        summary=" | ".join(summary_parts),
        author=f"@{handle}" if handle else "",
        tags=tags,
        extra=extra,
    )


def _fetch_twitterapi_io(
    config: AppConfig,
    storage: RadarStorage,
) -> tuple[list[RadarItem], SourceRunResult]:
    api_key = config.x_api_key.strip()
    list_id = config.x_list_id.strip()
    if not api_key or not list_id:
        return (
            [],
            SourceRunResult(
                source_id="x_provider",
                source_name="X (twitterapi.io)",
                section="x",
                status="warn",
                error="Missing X_API_KEY or X_LIST_ID for twitterapi_io",
            ),
        )

    saved_since = _safe_int(storage.get_state(_STATE_KEY_TWITTERAPI_IO))
    since_time = saved_since if saved_since is not None else _default_since_epoch(config.window_hours)

    headers = {
        "X-API-Key": api_key,
        "Accept": "application/json",
    }

    raw_tweets: list[dict[str, Any]] = []
    cursor: str | None = None
    for page_idx in range(_MAX_PAGES):
        if page_idx > 0:
            time.sleep(0.5)
        params: dict[str, str] = {
            "listId": list_id,
            "includeReplies": "true" if config.x_include_replies else "false",
            "includeParentTweet": "true",
            "sinceTime": str(since_time),
        }
        if cursor:
            params["cursor"] = cursor
        request_url = f"{_TWITTERAPI_IO_LIST_URL}?{urlencode(params)}"
        try:
            payload = fetch_json(request_url, headers=headers, timeout=config.http_timeout)
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and raw_tweets:
                break
            raise

        page_tweets = _extract_tweet_list(payload)
        raw_tweets.extend(page_tweets)

        has_next = isinstance(payload, dict) and bool(payload.get("has_next_page"))
        next_cursor = payload.get("next_cursor") if isinstance(payload, dict) else None
        if not has_next or not next_cursor:
            break
        cursor = str(next_cursor)

    items: list[RadarItem] = []
    max_ts = saved_since or 0
    for tweet in raw_tweets:
        item = _tweet_to_item(tweet, provider_tag="twitterapi_io")
        if item is None:
            continue
        items.append(item)
        if item.published_at is not None:
            max_ts = max(max_ts, int(item.published_at.timestamp()))

    if max_ts > (saved_since or 0):
        storage.set_state(_STATE_KEY_TWITTERAPI_IO, str(max_ts + 1))

    return (
        items,
        SourceRunResult(
            source_id="x_provider",
            source_name="X (twitterapi.io)",
            section="x",
            status="ok",
            fetched_count=len(raw_tweets),
            filtered_count=len(items),
        ),
    )


def _fetch_socialdata(
    config: AppConfig,
    storage: RadarStorage,
) -> tuple[list[RadarItem], SourceRunResult]:
    api_key = config.x_api_key.strip()
    handles = [h.strip().lstrip("@") for h in config.x_handles if h.strip().lstrip("@")]
    if not api_key or not handles:
        return (
            [],
            SourceRunResult(
                source_id="x_provider",
                source_name="X (SocialData)",
                section="x",
                status="warn",
                error="Missing X_API_KEY or X_HANDLES for socialdata",
            ),
        )

    saved_since = _safe_int(storage.get_state(_STATE_KEY_SOCIALDATA))
    since_time = saved_since if saved_since is not None else _default_since_epoch(config.window_hours)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }

    raw_tweets: list[dict[str, Any]] = []
    for idx in range(0, len(handles), _SOCIALDATA_BATCH_SIZE):
        batch = handles[idx : idx + _SOCIALDATA_BATCH_SIZE]
        from_clause = " OR ".join(f"from:{handle}" for handle in batch)
        query = f"({from_clause}) filter:self_threads since_time:{since_time}"

        cursor: str | None = None
        for _ in range(_MAX_PAGES):
            params: dict[str, str] = {"query": query, "type": "Latest"}
            if cursor:
                params["cursor"] = cursor
            request_url = f"{_SOCIALDATA_SEARCH_URL}?{urlencode(params)}"
            payload = fetch_json(request_url, headers=headers, timeout=config.http_timeout)

            page_tweets = _extract_tweet_list(payload)
            raw_tweets.extend(page_tweets)

            next_cursor = payload.get("next_cursor") if isinstance(payload, dict) else None
            if not next_cursor:
                break
            cursor = str(next_cursor)

    tweets_by_id: dict[str, dict[str, Any]] = {}
    for tweet in raw_tweets:
        tid = _extract_tweet_id(tweet)
        if tid:
            tweets_by_id[tid] = tweet

    parent_cache: dict[str, dict[str, Any] | None] = {}
    items: list[RadarItem] = []
    max_ts = saved_since or 0

    for tweet in raw_tweets:
        reply_id = str(
            tweet.get("in_reply_to_status_id_str")
            or tweet.get("in_reply_to_status_id")
            or ""
        ).strip()

        parent_tweet: dict[str, Any] | None = None
        if reply_id:
            if reply_id in tweets_by_id:
                parent_tweet = tweets_by_id[reply_id]
            elif reply_id in parent_cache:
                parent_tweet = parent_cache[reply_id]
            else:
                try:
                    parent_url = _SOCIALDATA_TWEET_URL.format(tweet_id=quote(reply_id, safe=""))
                    fetched_parent = fetch_json(parent_url, headers=headers, timeout=config.http_timeout)
                    if isinstance(fetched_parent, dict):
                        parent_tweet = fetched_parent
                except Exception:
                    parent_tweet = None
                parent_cache[reply_id] = parent_tweet

        item = _tweet_to_item(tweet, provider_tag="socialdata", parent_override=parent_tweet)
        if item is None:
            continue
        items.append(item)
        if item.published_at is not None:
            max_ts = max(max_ts, int(item.published_at.timestamp()))

    if max_ts > (saved_since or 0):
        storage.set_state(_STATE_KEY_SOCIALDATA, str(max_ts + 1))

    return (
        items,
        SourceRunResult(
            source_id="x_provider",
            source_name="X (SocialData)",
            section="x",
            status="ok",
            fetched_count=len(raw_tweets),
            filtered_count=len(items),
        ),
    )


def _extract_tweet_list(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("tweets", "data", "results", "statuses"):
            val = payload.get(key)
            if isinstance(val, list):
                return [item for item in val if isinstance(item, dict)]
    return []


_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_LINK_OR_MENTION_RE = re.compile(r"https?://\S+|@[A-Za-z0-9_]{1,15}")


def engagement_score(item: RadarItem) -> float:
    extra = item.extra or {}
    return (
        float(extra.get("likes") or 0)
        + 2.0 * float(extra.get("retweets") or 0)
        + 2.0 * float(extra.get("bookmarks") or 0)
        + float(extra.get("views") or 0) / 200.0
    )


def filter_and_rank_x_items(
    items: list[RadarItem],
    keywords: list[str],
    max_items: int = 40,
) -> tuple[list[RadarItem], int]:
    """Drop link-only / off-topic tweets, keep the most engaging ones. Returns (kept, dropped_count)."""
    from ai_radar.config import matches_ai_keywords

    kept: list[RadarItem] = []
    for item in items:
        blob = item.summary or item.title
        own_text = _LINK_OR_MENTION_RE.sub("", blob).strip()
        # Chinese packs more meaning per character than English.
        min_len = 8 if _CJK_RE.search(own_text) else 15
        if len(own_text) < min_len:
            continue
        if keywords and not matches_ai_keywords(blob, keywords):
            continue
        kept.append(item)
    dropped = len(items) - len(kept)
    kept.sort(key=engagement_score, reverse=True)
    if max_items > 0 and len(kept) > max_items:
        dropped += len(kept) - max_items
        kept = kept[:max_items]
    return kept, dropped

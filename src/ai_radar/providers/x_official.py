"""Official-account radar: community projects that official X accounts endorse.

For each configured official account (e.g. @googledevs) we read its latest tweets,
including replies, and detect four kinds of "endorsement" of community work:

- 转发   : a plain retweet of a community post
- 引用点评: a quote tweet of a community post (official comment attached)
- 回复   : an official reply under a community post ("this is awesome")
- 官方精选: an official post / self-reply thread that links to community posts via t.co
           (e.g. "Here are our favorite /swarm builds" followed by one link per build)

Official original posts that endorse nobody are emitted separately as official news,
which feeds the "tools tips / information edge" section.

Cost control: one page (~20 tweets) per account per run, already-processed tweets are
skipped via a per-account timestamp cursor, and community tweets are hydrated in one batch.
"""

from __future__ import annotations

import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode, urlsplit

from ai_radar.config import AppConfig
from ai_radar.http_client import fetch_json
from ai_radar.models import RadarItem, SourceRunResult, canonicalize_url, make_item_key, parse_datetime
from ai_radar.providers.x_provider import (
    _extract_handle,
    _extract_media_urls,
    _extract_tweet_id,
    _extract_tweet_text,
)
from ai_radar.storage import RadarStorage

_USER_TWEETS_URL = "https://api.twitterapi.io/twitter/user/last_tweets"
_TWEETS_BY_IDS_URL = "https://api.twitterapi.io/twitter/tweets"
_STATE_KEY = "x_official:{handle}:since_time"
_TCO_RE = re.compile(r"https://t\.co/[A-Za-z0-9]+")
_MENTION_RE = re.compile(r"@[A-Za-z0-9_]{1,15}")
_STATUS_URL_RE = re.compile(r"^https?://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status/(\d+)")
_DEFAULT_LOOKBACK_HOURS = 72
_MAX_TCO_RESOLVES = 80
_HYDRATE_BATCH = 50

SECTION_PICKS = "official_picks"
SECTION_POSTS = "official_posts"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        return None


_NO_REDIRECT_OPENER = urllib.request.build_opener(_NoRedirect)


def resolve_tco(url: str, timeout: int = 10) -> str:
    """Return the redirect target of a t.co short link without following it ('' on failure)."""
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
    try:
        with _NO_REDIRECT_OPENER.open(req, timeout=timeout) as resp:
            return str(resp.headers.get("Location") or "")
    except urllib.error.HTTPError as exc:
        if 300 <= exc.code < 400 and exc.headers is not None:
            return str(exc.headers.get("Location") or "")
        return ""
    except (urllib.error.URLError, TimeoutError, OSError):
        return ""


def _status_ref(url: str) -> tuple[str, str] | None:
    match = _STATUS_URL_RE.match(url or "")
    if not match:
        return None
    return match.group(1), match.group(2)


def _entity_urls(tweet: dict[str, Any]) -> dict[str, str]:
    """Map t.co -> expanded URL using tweet entities when the API provides them."""
    mapping: dict[str, str] = {}
    entities = tweet.get("entities")
    if isinstance(entities, dict):
        for ent in entities.get("urls") or []:
            if isinstance(ent, dict):
                short = str(ent.get("url") or "")
                expanded = str(ent.get("expanded_url") or "")
                if short and expanded:
                    mapping[short] = expanded
    return mapping


def _strip_links(text: str) -> str:
    return _TCO_RE.sub("", text or "").strip()


def _first_line(text: str, limit: int = 90) -> str:
    line = next((ln.strip() for ln in (text or "").splitlines() if ln.strip()), "")
    return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"


def _engagement(tweet: dict[str, Any]) -> dict[str, int]:
    out: dict[str, int] = {}
    for out_key, key in (
        ("likes", "likeCount"),
        ("retweets", "retweetCount"),
        ("replies", "replyCount"),
        ("bookmarks", "bookmarkCount"),
        ("views", "viewCount"),
    ):
        val = tweet.get(key)
        if isinstance(val, (int, float)) and val >= 0:
            out[out_key] = int(val)
    return out


class XBudget:
    """Rough twitterapi.io spend tracker: $0.15 per 1,000 tweets, a call costs at least one tweet."""

    PER_TWEET = 0.00015

    def __init__(self, limit_usd: float | None = None) -> None:
        self.limit = limit_usd
        self.spent = 0.0

    def charge(self, tweets: int) -> None:
        self.spent += max(1, tweets) * self.PER_TWEET

    @property
    def exhausted(self) -> bool:
        return self.limit is not None and self.spent >= self.limit


def _fetch_user_page(
    handle: str, api_key: str, timeout: int, cursor: str | None = None
) -> tuple[list[dict[str, Any]], str | None]:
    query: dict[str, str] = {"userName": handle, "includeReplies": "true"}
    if cursor:
        query["cursor"] = cursor
    payload = fetch_json(
        f"{_USER_TWEETS_URL}?{urlencode(query)}",
        headers={"X-API-Key": api_key, "Accept": "application/json"},
        timeout=timeout,
    )
    if not isinstance(payload, dict):
        return [], None
    if str(payload.get("status") or "success").lower() not in ("success", "ok"):
        raise RuntimeError(str(payload.get("msg") or payload.get("message") or "twitterapi.io error"))
    data = payload.get("data")
    tweets = data.get("tweets") if isinstance(data, dict) else payload.get("tweets")
    nxt = payload.get("next_cursor") if payload.get("has_next_page") else None
    return [t for t in (tweets or []) if isinstance(t, dict)], (str(nxt) if nxt else None)


def _fetch_user_tweets(
    handle: str,
    api_key: str,
    timeout: int,
    *,
    since_ts: int = 0,
    max_pages: int = 1,
    budget: XBudget | None = None,
) -> list[dict[str, Any]]:
    """Newest-first timeline pages until tweets get older than since_ts (or max_pages / budget)."""
    out: list[dict[str, Any]] = []
    cursor: str | None = None
    for page in range(max(1, max_pages)):
        if budget is not None and budget.exhausted:
            break
        if page:
            time.sleep(0.3)
        tweets, cursor = _fetch_user_page(handle, api_key, timeout, cursor)
        if budget is not None:
            budget.charge(len(tweets))
        out.extend(tweets)
        oldest = min(
            (int(d.timestamp()) for d in (parse_datetime(t.get("createdAt")) for t in tweets) if d),
            default=0,
        )
        if not tweets or not cursor or (since_ts and oldest and oldest < since_ts):
            break
    return out


def _hydrate_tweets(ids: list[str], api_key: str, timeout: int) -> dict[str, dict[str, Any]]:
    """Fetch community tweets by id in batches (best effort; returns what it can)."""
    found: dict[str, dict[str, Any]] = {}
    for start in range(0, len(ids), _HYDRATE_BATCH):
        batch = ids[start : start + _HYDRATE_BATCH]
        try:
            payload = fetch_json(
                f"{_TWEETS_BY_IDS_URL}?{urlencode({'tweet_ids': ','.join(batch)})}",
                headers={"X-API-Key": api_key, "Accept": "application/json"},
                timeout=timeout,
            )
        except Exception as exc:
            print(f"[warn] x_official hydrate failed: {exc}", file=sys.stderr)
            break
        tweets = payload.get("tweets") if isinstance(payload, dict) else None
        if tweets is None and isinstance(payload, dict) and isinstance(payload.get("data"), dict):
            tweets = payload["data"].get("tweets")
        for tw in tweets or []:
            if isinstance(tw, dict):
                tid = _extract_tweet_id(tw)
                if tid:
                    found[tid] = tw
    return found


def classify_official_tweet(
    tweet: dict[str, Any],
    official_handle: str,
    official_set: set[str] | Any,
    resolve: Any = None,
    resolve_budget: list[int] | None = None,
) -> tuple[list[dict[str, Any]], bool]:
    """Return (endorsements, is_plain_official_post) for one official tweet.

    Each endorsement dict: {kind, target_handle, target_id, target_tweet (optional), comment}.
    """
    endorsements: list[dict[str, Any]] = []
    text = _extract_tweet_text(tweet)
    comment = _strip_links(text)
    budget = resolve_budget if resolve_budget is not None else [_MAX_TCO_RESOLVES]
    resolver = resolve or resolve_tco

    def _is_community(handle: str) -> bool:
        if not handle:
            return False
        if callable(official_set):
            return not official_set(handle)
        return handle.lower() not in official_set

    if tweet.get("isRetweet"):
        inner = tweet.get("retweeted_tweet")
        if isinstance(inner, dict):
            h = _extract_handle(inner)
            if _is_community(h):
                endorsements.append(
                    {"kind": "转发", "target_handle": h, "target_id": _extract_tweet_id(inner),
                     "target_tweet": inner, "comment": ""}
                )
        return endorsements, False

    if tweet.get("isQuote"):
        inner = tweet.get("quoted_tweet")
        if isinstance(inner, dict):
            h = _extract_handle(inner)
            if _is_community(h):
                endorsements.append(
                    {"kind": "引用点评", "target_handle": h, "target_id": _extract_tweet_id(inner),
                     "target_tweet": inner, "comment": comment}
                )

    reply_to = str(tweet.get("inReplyToUsername") or "").lstrip("@")
    if tweet.get("isReply") and _is_community(reply_to):
        endorsements.append(
            {"kind": "回复", "target_handle": reply_to, "target_id": str(tweet.get("inReplyToId") or ""),
             "target_tweet": None, "comment": comment}
        )

    # Curated links (official post or self-reply thread linking to community tweets).
    expanded = _entity_urls(tweet)
    seen_targets = {(e["target_handle"].lower(), e["target_id"]) for e in endorsements}
    for short in _TCO_RE.findall(text or ""):
        target = expanded.get(short, "")
        if not target and budget[0] > 0:
            budget[0] -= 1
            target = resolver(short)
        ref = _status_ref(target)
        if not ref:
            continue
        h, tid = ref
        if _is_community(h) and (h.lower(), tid) not in seen_targets:
            seen_targets.add((h.lower(), tid))
            endorsements.append(
                {"kind": "官方精选", "target_handle": h, "target_id": tid, "target_tweet": None,
                 "comment": comment}
            )

    is_plain_post = (
        not endorsements
        and not tweet.get("isRetweet")
        and (not tweet.get("isReply") or reply_to.lower() == official_handle.lower())
    )
    return endorsements, is_plain_post


def _thread_root_text(tweets_by_id: dict[str, dict[str, Any]], tweet: dict[str, Any]) -> str:
    """For self-reply threads, return the root post text (gives context like 'favorite builds')."""
    parent_id = str(tweet.get("inReplyToId") or "")
    hops = 0
    root_text = ""
    while parent_id and parent_id in tweets_by_id and hops < 10:
        parent = tweets_by_id[parent_id]
        root_text = _extract_tweet_text(parent)
        parent_id = str(parent.get("inReplyToId") or "")
        hops += 1
    return root_text


def fetch_official_items(
    config: AppConfig,
    storage: RadarStorage,
    now_utc: datetime | None = None,
    *,
    since_utc: datetime | None = None,
    until_utc: datetime | None = None,
    max_pages: int = 1,
    budget: XBudget | None = None,
    use_cursor_state: bool = True,
    max_tco_resolves: int = _MAX_TCO_RESOLVES,
) -> tuple[list[RadarItem], SourceRunResult]:
    """Fetch official accounts and build community-pick + official-post items.

    Daily mode (defaults): one page per account, skipping tweets already processed.
    Backfill mode: pass since/until, max_pages and a budget, and use_cursor_state=False.
    """
    result = SourceRunResult(
        source_id="x_official",
        source_name="X 官方号点名",
        section=SECTION_PICKS,
        status="disabled",
    )
    accounts = [a for a in config.x_official_accounts if a.get("handle")]
    api_key = config.x_api_key.strip()
    if not config.x_official_enabled or not accounts:
        return [], result
    if not api_key:
        result.status = "warn"
        result.error = "X_API_KEY missing; official accounts skipped"
        return [], result

    started = time.perf_counter()
    now = now_utc or datetime.now(timezone.utc)
    default_since = int(
        (since_utc or (now - timedelta(hours=config.x_official_lookback_hours))).timestamp()
    )
    until_ts = int(until_utc.timestamp()) if until_utc else 0
    official_set = {str(a["handle"]).lstrip("@").lower() for a in accounts}
    org_by_handle = {str(a["handle"]).lstrip("@").lower(): str(a.get("org") or "") for a in accounts}
    org_prefixes = {
        re.sub(r"[^a-z0-9]", "", str(a.get("org") or "").lower())
        for a in accounts
        if len(re.sub(r"[^a-z0-9]", "", str(a.get("org") or "").lower())) >= 4
    }
    not_community = {h.lower().lstrip("@") for h in config.x_official_not_community}

    def is_not_community(handle: str) -> bool:
        """Official accounts, their regional/sub accounts (e.g. TripoAI_Japan) and company execs."""
        h = handle.lower()
        return h in official_set or h in not_community or any(h.startswith(p) for p in org_prefixes)

    picks: dict[str, dict[str, Any]] = {}  # key: community tweet id
    posts: list[RadarItem] = []
    errors: list[str] = []
    fetched = 0
    tco_budget = [max_tco_resolves]

    for account in accounts:
        handle = str(account["handle"]).lstrip("@")
        state_key = _STATE_KEY.format(handle=handle.lower())
        saved = storage.get_state(state_key) if use_cursor_state else None
        since = max(int(saved), default_since) if saved and saved.isdigit() else default_since
        if budget is not None and budget.exhausted:
            errors.append(f"@{handle}: skipped (X budget reached)")
            continue
        try:
            tweets = _fetch_user_tweets(
                handle, api_key, config.http_timeout, since_ts=since, max_pages=max_pages, budget=budget
            )
        except Exception as exc:
            errors.append(f"@{handle}: {type(exc).__name__}: {exc}")
            continue
        fetched += len(tweets)
        by_id = {_extract_tweet_id(t): t for t in tweets}
        max_ts = since

        for tw in tweets:
            created = parse_datetime(tw.get("createdAt"))
            if created is None or int(created.timestamp()) <= since:
                continue
            if until_ts and int(created.timestamp()) >= until_ts:
                continue
            max_ts = max(max_ts, int(created.timestamp()))
            endorsements, plain = classify_official_tweet(tw, handle, is_not_community, resolve_budget=tco_budget)
            official_url = str(tw.get("url") or f"https://x.com/{handle}/status/{_extract_tweet_id(tw)}")

            if endorsements:
                context = _strip_links(_thread_root_text(by_id, tw)) if tw.get("isReply") else ""
                for e in endorsements:
                    if not e["target_id"]:
                        continue
                    entry = picks.setdefault(
                        e["target_id"],
                        {"handle": e["target_handle"], "tweet": e.get("target_tweet"), "endorsers": [],
                         "first_at": created},
                    )
                    if entry["tweet"] is None and e.get("target_tweet"):
                        entry["tweet"] = e["target_tweet"]
                    entry["first_at"] = min(entry["first_at"], created)
                    entry["endorsers"].append(
                        {
                            "by": f"@{handle}",
                            "org": org_by_handle.get(handle.lower(), ""),
                            "kind": e["kind"],
                            "comment": e["comment"][:280],
                            "context": context[:200],
                            "url": official_url,
                            **_engagement(tw),
                        }
                    )
            elif plain:
                text = _extract_tweet_text(tw)
                if len(_strip_links(text)) < 15:
                    continue  # bare-link / emoji-only posts carry no information
                canonical = canonicalize_url(official_url)
                posts.append(
                    RadarItem(
                        item_key=make_item_key(canonical, f"x_official:{_extract_tweet_id(tw)}"),
                        canonical_url=canonical,
                        source_id="x_official",
                        source_name="X 官方号",
                        section=SECTION_POSTS,
                        group=f"@{handle}",
                        title=f"@{handle}: {_first_line(text)}",
                        url=official_url,
                        published_at=created,
                        summary=text,
                        author=f"@{handle}",
                        tags=["x", "official", org_by_handle.get(handle.lower(), "")],
                        extra={"tweet_id": _extract_tweet_id(tw), **_engagement(tw)},
                    )
                )
        if use_cursor_state and max_ts > since:
            storage.set_state(state_key, str(max_ts))

    # Hydrate community tweets we only know by id (replies, t.co picks).
    missing = [tid for tid, entry in picks.items() if entry["tweet"] is None]
    if missing:
        hydrated = _hydrate_tweets(missing, api_key, config.http_timeout)
        if budget is not None:
            budget.charge(len(hydrated))
        for tid, tw in hydrated.items():
            if tid in picks:
                picks[tid]["tweet"] = tw

    pick_items: list[RadarItem] = []
    for tid, entry in picks.items():
        community = entry["tweet"] or {}
        handle = _extract_handle(community) or entry["handle"]
        text = _extract_tweet_text(community)
        # Plain official replies to people with no project content are usually support chatter.
        kinds = {e["kind"] for e in entry["endorsers"]}
        media = _extract_media_urls(community) if community else []
        if kinds == {"回复"}:
            # Keep official replies only when they say something ("+1" / "thanks" is chatter)
            # and the community post shows something (media or a link).
            longest = max(len(_MENTION_RE.sub("", e["comment"]).strip()) for e in entry["endorsers"])
            if longest < 12 or not community or (not media and "http" not in text):
                continue
        url = f"https://x.com/{handle}/status/{tid}"
        canonical = canonicalize_url(url)
        title_text = _first_line(text) or _first_line(entry["endorsers"][0]["comment"]) or "社区作品"
        extra: dict[str, Any] = {
            "tweet_id": tid,
            "endorsers": entry["endorsers"],
            "endorsement_count": len({e["by"] for e in entry["endorsers"]}),
            **_engagement(community),
        }
        if media:
            extra["media_urls"] = media[:4]
        pick_items.append(
            RadarItem(
                item_key=make_item_key(canonical, f"x_official_pick:{tid}"),
                canonical_url=canonical,
                source_id="x_official",
                source_name="X 官方号点名",
                section=SECTION_PICKS,
                group="官方点名的社区作品",
                title=f"@{handle}: {title_text}",
                url=url,
                published_at=entry["first_at"],
                summary=text,
                author=f"@{handle}",
                tags=["x", "official_pick"] + sorted(kinds),
                extra=extra,
            )
        )

    pick_items.sort(
        key=lambda it: (it.extra.get("endorsement_count", 0), it.extra.get("likes", 0)),
        reverse=True,
    )
    result.status = "warn" if errors and not (pick_items or posts) else "ok"
    result.fetched_count = fetched
    result.filtered_count = len(pick_items) + len(posts)
    result.elapsed_ms = int((time.perf_counter() - started) * 1000)
    result.error = " / ".join(errors)
    result.note = f"社区作品 {len(pick_items)} 条，官方动态 {len(posts)} 条"
    return pick_items + posts, result

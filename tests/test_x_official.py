from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai_radar.config import AppConfig
from ai_radar.providers import x_official
from ai_radar.providers.x_official import classify_official_tweet, fetch_official_items
from ai_radar.storage import RadarStorage

OFFICIAL = {"googledevs", "googleaistudio"}


def _tw(tid: str, text: str, **kw: object) -> dict:
    base = {
        "id": tid,
        "text": text,
        "author": {"userName": kw.pop("author", "googledevs")},
        "createdAt": kw.pop("createdAt", datetime.now(timezone.utc).strftime("%a %b %d %H:%M:%S +0000 %Y")),
        "isReply": False,
        "isQuote": False,
        "isRetweet": False,
        "likeCount": 10,
    }
    base.update(kw)
    return base


class TestClassify(unittest.TestCase):
    def test_self_thread_curation_resolves_tco_to_community_author(self) -> None:
        tw = _tw(
            "2",
            "Mexico City recreated in Blender with /swarm\nhttps://t.co/MQNs6tJ4T5",
            isReply=True,
            inReplyToUsername="googledevs",
            inReplyToId="1",
        )
        resolver = lambda url: "https://x.com/thtbee_/status/2120958666480513310/video/1"
        ends, plain = classify_official_tweet(tw, "googledevs", OFFICIAL, resolve=resolver)
        self.assertFalse(plain)
        self.assertEqual(len(ends), 1)
        self.assertEqual(ends[0]["kind"], "官方精选")
        self.assertEqual(ends[0]["target_handle"], "thtbee_")
        self.assertEqual(ends[0]["target_id"], "2120958666480513310")
        self.assertIn("Mexico City", ends[0]["comment"])

    def test_retweet_of_other_official_is_not_a_community_pick(self) -> None:
        tw = _tw("3", "RT @GoogleAIStudio: x", isRetweet=True,
                 retweeted_tweet=_tw("4", "x", author="GoogleAIStudio"))
        ends, plain = classify_official_tweet(tw, "googledevs", OFFICIAL, resolve=lambda u: "")
        self.assertEqual(ends, [])
        self.assertFalse(plain)

    def test_quote_and_reply_to_community(self) -> None:
        q = _tw("5", "Love this build!", isQuote=True, quoted_tweet=_tw("6", "my game", author="maker"))
        ends, _ = classify_official_tweet(q, "googledevs", OFFICIAL, resolve=lambda u: "")
        self.assertEqual([(e["kind"], e["target_handle"]) for e in ends], [("引用点评", "maker")])

        r = _tw("7", "This is awesome", isReply=True, inReplyToUsername="maker2", inReplyToId="8")
        ends, plain = classify_official_tweet(r, "googledevs", OFFICIAL, resolve=lambda u: "")
        self.assertEqual([(e["kind"], e["target_id"]) for e in ends], [("回复", "8")])
        self.assertFalse(plain)

    def test_plain_announcement_is_official_post(self) -> None:
        tw = _tw("9", "New in the Gemini API: native file slicing controls")
        ends, plain = classify_official_tweet(tw, "googledevs", OFFICIAL, resolve=lambda u: "")
        self.assertEqual(ends, [])
        self.assertTrue(plain)


class TestFetchOfficial(unittest.TestCase):
    def _config(self, tmp: str) -> AppConfig:
        root = Path(tmp)
        return AppConfig(
            project_root=root,
            data_dir=root,
            db_path=root / "r.db",
            daily_dir=root / "daily",
            sources_path=root / "s.yaml",
            prompt_path=root / "p.md",
            x_api_key="test",
            x_official_enabled=True,
            x_official_accounts=[{"handle": "googledevs", "org": "Google"}],
        )

    def test_end_to_end_picks_hydration_and_cursor(self) -> None:
        now = datetime.now(timezone.utc)
        fmt = "%a %b %d %H:%M:%S +0000 %Y"
        root = _tw("1", "Gemini 4 Neon dropped and you swarmed it. Here are our favorite builds",
                   createdAt=(now - timedelta(hours=2)).strftime(fmt), likeCount=10136)
        pick = _tw("2", "3D truck built with 100+ swarms https://t.co/abc", isReply=True,
                   inReplyToUsername="googledevs", inReplyToId="1",
                   createdAt=(now - timedelta(hours=1)).strftime(fmt))
        old = _tw("0", "Old announcement that is long enough", createdAt=(now - timedelta(days=10)).strftime(fmt))
        community = _tw("555", "my armored truck, made in Antigravity", author="venturetwins", likeCount=669,
                        extendedEntities={"media": [{"media_url_https": "https://pbs.twimg.com/x.jpg"}]})

        def fake_fetch_json(url: str, **kw: object) -> dict:
            if "last_tweets" in url:
                return {"status": "success", "data": {"tweets": [pick, root, old]}}
            if "tweet_ids" in url:
                return {"tweets": [community]}
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._config(tmp)
            with patch.object(x_official, "fetch_json", side_effect=fake_fetch_json), \
                 patch.object(x_official, "resolve_tco",
                              return_value="https://x.com/venturetwins/status/555/video/1"), \
                 RadarStorage(cfg.db_path) as storage:
                items, res = fetch_official_items(cfg, storage, now)
                picks = [i for i in items if i.section == "official_picks"]
                posts = [i for i in items if i.section == "official_posts"]
                self.assertEqual(len(picks), 1)
                self.assertEqual(picks[0].url, "https://x.com/venturetwins/status/555")
                self.assertIn("armored truck", picks[0].summary)
                self.assertEqual(picks[0].extra["endorsers"][0]["kind"], "官方精选")
                self.assertIn("favorite builds", picks[0].extra["endorsers"][0]["context"])
                self.assertEqual(picks[0].extra["likes"], 669)
                self.assertEqual([p.extra["tweet_id"] for p in posts], ["1"])  # old one outside window
                self.assertEqual(res.status, "ok")

                # Second run: cursor skips everything already processed.
                items2, _ = fetch_official_items(cfg, storage, now)
                self.assertEqual(items2, [])

    def test_disabled_without_accounts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._config(tmp)
            cfg.x_official_accounts = []
            with RadarStorage(cfg.db_path) as storage:
                items, res = fetch_official_items(cfg, storage)
        self.assertEqual(items, [])
        self.assertEqual(res.status, "disabled")


if __name__ == "__main__":
    unittest.main()


class TestNonCommunity(unittest.TestCase):
    def test_sub_accounts_and_execs_are_not_picks(self) -> None:
        now = datetime.now(timezone.utc)
        fmt = "%a %b %d %H:%M:%S +0000 %Y"
        t = (now - timedelta(hours=1)).strftime(fmt)
        tweets = [
            _tw("1", "RT", author="tripoai", isRetweet=True, createdAt=t,
                retweeted_tweet=_tw("11", "Japan event", author="TripoAI_Japan")),
            _tw("2", "@sundarpichai +1", author="tripoai", isReply=True, createdAt=t,
                inReplyToUsername="sundarpichai", inReplyToId="12"),
            _tw("3", "RT", author="tripoai", isRetweet=True, createdAt=t,
                retweeted_tweet=_tw("13", "my game https://t.co/x", author="MengTo")),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = AppConfig(project_root=root, data_dir=root, db_path=root / "r.db",
                            daily_dir=root / "d", sources_path=root / "s", prompt_path=root / "p",
                            x_api_key="k", x_official_enabled=True,
                            x_official_accounts=[{"handle": "tripoai", "org": "Tripo"}],
                            x_official_not_community=["sundarpichai"])
            fake = lambda url, **kw: {"status": "success", "data": {"tweets": tweets}} if "last_tweets" in url else {"tweets": []}
            with patch.object(x_official, "fetch_json", side_effect=fake), \
                 patch.object(x_official, "resolve_tco", return_value=""), \
                 RadarStorage(cfg.db_path) as storage:
                items, _ = fetch_official_items(cfg, storage, now)
        picks = [i.author for i in items if i.section == "official_picks"]
        self.assertEqual(picks, ["@MengTo"])

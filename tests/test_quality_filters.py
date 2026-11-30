from __future__ import annotations

from datetime import datetime, timezone
import unittest
from unittest.mock import patch

from ai_radar.config import matches_ai_keywords
from ai_radar.models import RadarItem, strip_sponsor_text
from ai_radar import repo_safety
from ai_radar.repo_safety import enrich_and_filter_github_items, suspicious_reason


def _repo_item(full_name: str, **extra: object) -> RadarItem:
    url = f"https://github.com/{full_name}"
    return RadarItem(
        item_key=full_name,
        canonical_url=url,
        source_id="github_trending",
        source_name="GitHub Trending",
        section="community",
        group="GitHub Trending",
        title=full_name,
        url=url,
        published_at=datetime(2026, 11, 30, tzinfo=timezone.utc),
        extra=dict(extra),
    )


class TestRepoSafety(unittest.TestCase):
    def test_real_star_farmed_repos_are_flagged(self) -> None:
        # Real numbers observed on 2026-11-30 via the GitHub API.
        for name, stars in (
            ("auk530/claude-code-cli-pro-reset", 215),
            ("demir02dz/claude-code-cli", 211),
            ("GGarces36/ai-coding-agent-tool", 210),
            ("Godswill1234-ux/pursr-qa-tool", 212),
        ):
            self.assertTrue(suspicious_reason(name, stars, 0), name)

    def test_real_legit_repos_pass(self) -> None:
        for name, stars, forks in (
            ("sol1560/Captae", 1450, 183),
            ("Nyxera0x/blueprint", 242, 33),
            ("nexu-io/opengame", 3974, 603),
            ("es-ine/mcp", 234, 12),
            ("anthropics/claude-code", 90000, 9000),
        ):
            self.assertEqual(suspicious_reason(name, stars, forks), "", name)

    def test_impersonation_names_without_counts(self) -> None:
        self.assertTrue(suspicious_reason("someone/claude-code", None, None))
        self.assertTrue(suspicious_reason("someone/codex-free-unlimited", None, None))
        self.assertEqual(suspicious_reason("someone/claude-code-skills-for-blender", None, None), "")
        self.assertTrue(suspicious_reason("BadGuy/anything", 5, 5, blocked_owners={"badguy"}))

    def test_enrich_fills_real_numbers_and_drops_suspicious(self) -> None:
        fake_api = {
            "https://api.github.com/repos/good/tool": {
                "stargazers_count": 500,
                "forks_count": 40,
                "language": "Rust",
            },
            "https://api.github.com/repos/bad/thing": {"stargazers_count": 300, "forks_count": 0},
        }
        with patch.object(repo_safety, "fetch_json", side_effect=lambda url, **kw: fake_api[url]):
            kept, dropped = enrich_and_filter_github_items(
                [_repo_item("good/tool"), _repo_item("bad/thing")]
            )
        self.assertEqual([i.title for i in kept], ["good/tool"])
        self.assertEqual(kept[0].extra["stars"], 500)
        self.assertEqual(kept[0].extra["language"], "Rust")
        self.assertEqual(len(dropped), 1)

    def test_enrich_api_failure_keeps_items_without_invented_numbers(self) -> None:
        with patch.object(repo_safety, "fetch_json", side_effect=OSError("rate limited")):
            kept, dropped = enrich_and_filter_github_items([_repo_item("good/tool")])
        self.assertEqual(len(kept), 1)
        self.assertNotIn("stars", kept[0].extra)
        self.assertEqual(dropped, [])


class TestSponsorAndKeywords(unittest.TestCase):
    def test_fireship_style_description_loses_ads(self) -> None:
        desc = (
            "Get 67% off VPS hosting with Hostinger's Black Friday sale. Use code FIRESHIP for an extra "
            "discount - https://hostinger.com/fireship The junior dev job is dead, open source is drowning "
            "in slop. Here are 10 trends every dev needs to watch in 2027. "
            "Want more Fireship? 🗞️ Newsletter: https://bytes.dev 🧠 Courses: https://fireship.dev"
        )
        cleaned = strip_sponsor_text(desc)
        self.assertNotIn("Hostinger", cleaned)
        self.assertNotIn("Newsletter", cleaned)
        self.assertIn("10 trends", cleaned)

    def test_keywords_are_whole_words(self) -> None:
        kws = ["claude", "ai", "agent"]
        self.assertFalse(matches_ai_keywords("Luciole Mono is a vibe-clauded derivative", kws))
        self.assertFalse(matches_ai_keywords("Daily email digest", kws))
        self.assertTrue(matches_ai_keywords("Built with Claude in a weekend", kws))
        self.assertTrue(matches_ai_keywords("AI-powered agent for CI", kws))


if __name__ == "__main__":
    unittest.main()

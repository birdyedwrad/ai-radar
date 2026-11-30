from __future__ import annotations

from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from ai_radar.setup_wizard import (
    extract_x_list_id,
    mask_secret,
    parse_github_repo,
    upsert_env_file,
    verify_llm_credentials,
)


class TestSetupWizard(unittest.TestCase):
    def test_parse_github_repo_variants(self) -> None:
        self.assertEqual(
            parse_github_repo("https://github.com/birdyedwrad/ai-radar.git"),
            "birdyedwrad/ai-radar",
        )
        self.assertEqual(
            parse_github_repo("https://github.com/birdyedwrad/ai-radar/"),
            "birdyedwrad/ai-radar",
        )
        self.assertEqual(
            parse_github_repo("git@github.com:birdyedwrad/ai-radar.git"),
            "birdyedwrad/ai-radar",
        )
        self.assertEqual(parse_github_repo("birdyedwrad/ai-radar"), "birdyedwrad/ai-radar")
        self.assertEqual(parse_github_repo("not a url"), "")

    def test_extract_x_list_id(self) -> None:
        self.assertEqual(extract_x_list_id("123456789012345"), "123456789012345")
        self.assertEqual(
            extract_x_list_id("https://x.com/i/lists/123456789012345?s=20"),
            "123456789012345",
        )
        self.assertEqual(
            extract_x_list_id("https://twitter.com/i/lists/987654321"),
            "987654321",
        )
        self.assertEqual(extract_x_list_id("https://x.com/home"), "")

    def test_mask_secret(self) -> None:
        self.assertEqual(mask_secret("sk-1234567890abcdef"), "sk-123...cdef")
        self.assertEqual(mask_secret("abcd1234"), "********")
        self.assertEqual(mask_secret(""), "")

    def test_upsert_env_file_preserves_comments_and_sets_0600(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".env"
            env_path.write_text(
                "# Keep comment\nRADAR_WINDOW_HOURS=48\nLLM_MODEL=old-model\n",
                encoding="utf-8",
            )
            upsert_env_file(
                env_path,
                {
                    "LLM_MODEL": "qwen3.8-flash",
                    "LLM_API_KEY": "sk-secret-value",
                },
            )
            content = env_path.read_text(encoding="utf-8")
            mode = stat.S_IMODE(env_path.stat().st_mode)

        self.assertIn("# Keep comment", content)
        self.assertIn("RADAR_WINDOW_HOURS=48", content)
        self.assertIn("LLM_MODEL=qwen3.8-flash", content)
        self.assertNotIn("old-model", content)
        self.assertIn("LLM_API_KEY=sk-secret-value", content)
        self.assertEqual(mode, 0o600)

    def test_verify_llm_credentials_success_and_http_error(self) -> None:
        with patch(
            "ai_radar.setup_wizard.post_json",
            return_value={"choices": [{"message": {"content": "Hi"}}]},
        ):
            ok, msg = verify_llm_credentials(
                "https://dashscope.aliyuncs.com/compatible-mode/v1",
                "sk-test",
                "qwen3.8-flash",
            )
        self.assertTrue(ok)
        self.assertIn("成功", msg)

        err = urllib.error.HTTPError(
            url="https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            code=401,
            msg="Unauthorized",
            hdrs=None,
            fp=None,
        )
        with patch("ai_radar.setup_wizard.post_json", side_effect=err):
            ok2, msg2 = verify_llm_credentials(
                "https://dashscope.aliyuncs.com/compatible-mode/v1",
                "sk-bad",
                "qwen3.8-flash",
            )
        self.assertFalse(ok2)
        self.assertIn("401", msg2)


if __name__ == "__main__":
    unittest.main()

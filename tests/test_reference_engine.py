import unittest
from unittest.mock import patch

from reference_engine import analyze_reference_video, download_public_reference, reference_style_prompt


class ReferenceEngineTests(unittest.TestCase):
    def test_requires_api_key(self):
        with self.assertRaisesRegex(ValueError, "API key"):
            analyze_reference_video("", b"video")

    def test_rejects_empty_video(self):
        with self.assertRaisesRegex(ValueError, "Upload"):
            analyze_reference_video("key", b"")

    def test_rejects_oversized_video_before_network(self):
        with self.assertRaisesRegex(ValueError, "20 MB"):
            analyze_reference_video("key", b"x" * (20 * 1024 * 1024 + 1))

    def test_rejects_unsupported_mime(self):
        with self.assertRaisesRegex(ValueError, "MP4"):
            analyze_reference_video("key", b"video", "text/plain")

    def test_requires_https_for_public_link(self):
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            download_public_reference("http://example.com/reel.mp4")

    @patch("requests.post")
    def test_successful_analysis_uses_gemini_default_without_missing_import(self, post):
        class Response:
            status_code = 200
            def json(self):
                return {"candidates":[{"content":{"parts":[{"text":'{\"hook_pattern\":\"curiosity\"}'}]}}]}
        post.return_value = Response()
        result = analyze_reference_video("test-key", b"video", "video/mp4")
        self.assertEqual(result["hook_pattern"], "curiosity")
        self.assertIn("gemini-", post.call_args.args[0])

    def test_style_prompt_is_safe_for_missing_blueprint(self):
        self.assertEqual(reference_style_prompt(None), "")

    def test_style_prompt_serializes_blueprint(self):
        value = reference_style_prompt({"hook_pattern": "curiosity opening"})
        self.assertIn("curiosity opening", value)


if __name__ == "__main__":
    unittest.main()

import unittest
from unittest.mock import Mock, patch

from model_router import PROVIDERS, generate


class ModelRouterTests(unittest.TestCase):
    @patch("model_router.requests.post")
    def test_gemini_response(self, post):
        response=Mock(status_code=200)
        response.json.return_value={"candidates":[{"content":{"parts":[{"text":"hello"}]}}]}
        post.return_value=response
        self.assertEqual(generate("key","prompt",provider="Gemini"),"hello")
        self.assertIn("generativelanguage.googleapis.com",post.call_args.args[0])

    @patch("model_router.requests.post")
    def test_openai_compatible_provider(self, post):
        response=Mock(status_code=200)
        response.json.return_value={"choices":[{"message":{"content":"hello"}}]}
        post.return_value=response
        self.assertEqual(generate("key","prompt",provider="OpenAI / ChatGPT"),"hello")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"],"Bearer key")

    @patch("model_router.requests.post")
    def test_anthropic_provider(self, post):
        response=Mock(status_code=200)
        response.json.return_value={"content":[{"type":"text","text":"hello"}]}
        post.return_value=response
        self.assertEqual(generate("key","prompt",provider="Claude (Anthropic)"),"hello")
        self.assertEqual(post.call_args.kwargs["headers"]["anthropic-version"],"2023-06-01")

    def test_all_provider_definitions_have_models_and_key_links(self):
        for config in PROVIDERS.values():
            self.assertTrue(config["models"])
            self.assertTrue(config["default_model"])
            self.assertTrue(config["key_url"])

    def test_missing_key_is_clear(self):
        with self.assertRaisesRegex(ValueError,"API key missing"):
            generate("","prompt",provider="OpenAI / ChatGPT")

    def test_unknown_provider_rejected(self):
        with self.assertRaisesRegex(ValueError,"Unsupported"):
            generate("key","prompt",provider="Imaginary")

    @patch("model_router.requests.post")
    def test_provider_error_is_reported(self, post):
        response=Mock(status_code=401,text="invalid key")
        response.json.return_value={"error":{"message":"invalid key"}}
        post.return_value=response
        with self.assertRaisesRegex(RuntimeError,"OpenAI / ChatGPT API \(401\)"):
            generate("bad","prompt",provider="OpenAI / ChatGPT")


if __name__ == "__main__":
    unittest.main()

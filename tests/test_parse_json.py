import unittest

from astra_agents import parse_json


class ParseJsonTests(unittest.TestCase):
    def test_parses_plain_json(self):
        self.assertEqual(parse_json('{"scenes": []}'), {"scenes": []})

    def test_parses_fenced_json(self):
        raw = '```json\n{"scenes": [{"voiceover": "Namaste"}]}\n```'
        self.assertEqual(parse_json(raw)["scenes"][0]["voiceover"], "Namaste")

    def test_extracts_embedded_object(self):
        self.assertEqual(parse_json('Result: {"ok": true}'), {"ok": True})

    def test_rejects_non_json(self):
        with self.assertRaises(ValueError):
            parse_json("not a JSON storyboard")


if __name__ == "__main__":
    unittest.main()
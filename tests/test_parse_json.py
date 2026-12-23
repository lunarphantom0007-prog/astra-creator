import unittest
from unittest.mock import patch

from astra_agents import parse_json, normalize_storyboard, run_pipeline, choose_topic
from media_engine import allocate_scene_durations, build_srt_captions, ken_burns_scale, make_thumbnail, make_voiceover_mp3
from research_engine import parse_google_trends_rss


class ParseJsonTests(unittest.TestCase):
    def test_parses_plain_json(self):
        self.assertEqual(parse_json('{"scenes": []}'), {"scenes": []})

    def test_parses_fenced_json(self):
        raw = '```json\n{"scenes": [{"voiceover": "Namaste"}]}\n```'
        self.assertEqual(parse_json(raw)["scenes"][0]["voiceover"], "Namaste")

    def test_extracts_embedded_object(self):
        self.assertEqual(parse_json('Result: {"ok": true}'), {"ok": True})

    def test_ignores_braces_in_leading_prose(self):
        raw = 'Example {not json}; actual result: {"scenes": []}'
        self.assertEqual(parse_json(raw), {"scenes": []})

    def test_rejects_non_json(self):
        with self.assertRaises(ValueError):
            parse_json("not a JSON storyboard")


class StoryboardTests(unittest.TestCase):
    def test_normalizes_incomplete_scene(self):
        result = normalize_storyboard(
            {"scenes": [{"voiceover": "Namaste", "visual_query": ""}, None]},
            "Unused script", "Indian history"
        )
        self.assertEqual(len(result["scenes"]), 1)
        self.assertEqual(result["scenes"][0]["visual_query"], "Indian history")
        self.assertEqual(result["scenes"][0]["motion_prompt"], "")

    def test_preserves_animation_prompts(self):
        result = normalize_storyboard(
            {"scenes": [{"voiceover": "Namaste", "visual_prompt": "2D illustration",
                         "motion_prompt": "Slow camera push", "character_notes": "Blue costume"}]},
            "Namaste", "Mythology"
        )
        scene = result["scenes"][0]
        self.assertEqual(scene["visual_prompt"], "2D illustration")
        self.assertEqual(scene["motion_prompt"], "Slow camera push")
        self.assertEqual(scene["character_notes"], "Blue costume")

    def test_falls_back_to_script_when_scenes_are_invalid(self):
        result = normalize_storyboard({"scenes": [None]}, "Pehla vakya. Doosra vakya.", "History")
        self.assertEqual(len(result["scenes"]), 2)


class TopicSelectionTests(unittest.TestCase):
    @patch("astra_agents.ask", return_value='{"index":1,"reason":"Better fit for mythology viewers."}')
    def test_selects_only_from_supplied_candidates(self, mocked_ask):
        ideas = [
            {"title":"Unrelated market update"},
            {"title":"A forgotten Mahabharata story"}
        ]
        selected = choose_topic("test-key", "Indian mythology", "Indian audience, 35+", ideas)
        self.assertEqual(selected["title"], "A forgotten Mahabharata story")
        self.assertIn("Better fit", selected["reason"])

    @patch("astra_agents.ask", side_effect=RuntimeError("quota unavailable"))
    def test_topic_fallback_prefers_niche_research_over_generic_trend(self, mocked_ask):
        ideas = [
            {"title": "Unrelated breaking trend", "source": "Google Trends India"},
            {"title": "A forgotten Ramayana story", "source": "DuckDuckGo · niche research"}
        ]
        selected = choose_topic("test-key", "Indian mythology", "Indian audience, 35+", ideas)
        self.assertEqual(selected["title"], "A forgotten Ramayana story")
        self.assertIn("niche-specific", selected["reason"])

    def test_empty_candidates_raise_clear_error(self):
        with self.assertRaises(ValueError):
            choose_topic("test-key", "Indian history", "Indian audience", [])


class PipelineTests(unittest.TestCase):
    @patch("astra_agents.ask")
    def test_pipeline_runs_all_eleven_stages_and_keeps_animation_prompts(self, mocked_ask):
        mocked_ask.side_effect = [
            "Research brief", "Audience insights", "Chosen angle", "Hindi narration",
            '{"scenes":[{"voiceover":"Hindi narration","visual_query":"temple","visual_prompt":"2D temple frame","motion_prompt":"Slow push-in","character_notes":"Same costume"}]}',
            "Voice direction", "QA review", "COMMANDER: APPROVE", "Captions", "Social growth plan", "Analytics plan"
        ]
        result = run_pipeline("test-key", "Ramayana", "Indian mythology", "Indian audience, 35+", 60, [])
        self.assertEqual(mocked_ask.call_count, 11)
        self.assertEqual(result["social_strategy"], "Social growth plan")
        self.assertEqual(result["storyboard"]["scenes"][0]["motion_prompt"], "Slow push-in")
        self.assertEqual(result["script"], "Hindi narration")


class GoogleTrendsTests(unittest.TestCase):
    def test_parses_india_trend_and_traffic_bucket(self):
        xml = """<rss xmlns:ht="https://trends.google.com/trending/rss"><channel>
          <item><title>Indian history</title><ht:approx_traffic>500+</ht:approx_traffic>
          <pubDate>Tue, 23 Dec 2026 10:00:00 GMT</pubDate>
          <ht:news_item><ht:news_item_title>History feature</ht:news_item_title>
          <ht:news_item_url>https://example.com/story</ht:news_item_url>
          <ht:news_item_source>Example</ht:news_item_source></ht:news_item></item>
        </channel></rss>"""
        result = parse_google_trends_rss(xml)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Indian history")
        self.assertEqual(result[0]["traffic"], "500+")
        self.assertEqual(result[0]["href"], "https://example.com/story")
        self.assertIn("not an exact search count", result[0]["body"])

    def test_invalid_feed_returns_empty_list(self):
        self.assertEqual(parse_google_trends_rss("not xml"), [])


class SceneTimingTests(unittest.TestCase):
    def test_scene_durations_sum_to_audio_duration(self):
        durations = allocate_scene_durations(60, [
            {"voiceover": "one two three"},
            {"voiceover": "one two"}
        ])
        self.assertAlmostEqual(sum(durations), 60)
        self.assertAlmostEqual(durations[0] / durations[1], 3 / 2)

    def test_empty_storyboard_has_no_durations(self):
        self.assertEqual(allocate_scene_durations(60, []), [])

    def test_srt_has_ordered_entries_and_timestamp_ranges(self):
        srt = build_srt_captions({"scenes":[
            {"voiceover":"पहला वाक्य। दूसरा वाक्य!"},
            {"voiceover":"तीसरा वाक्य।"}
        ]})
        self.assertIn("1\n00:00:00,000 -->", srt)
        self.assertIn("2\n", srt)
        self.assertIn("तीसरा वाक्य।", srt)

    def test_empty_srt_for_empty_storyboard(self):
        self.assertEqual(build_srt_captions({"scenes":[]}), "")

    def test_srt_uses_edited_script_when_supplied(self):
        srt = build_srt_captions({"scenes":[{"voiceover":"Old narration."}]},
                                 script="नया वाक्य। दूसरा वाक्य।")
        self.assertIn("नया वाक्य।", srt)
        self.assertIn("दूसरा वाक्य।", srt)
        self.assertNotIn("Old narration.", srt)

    @patch("gtts.gTTS")
    def test_make_voiceover_mp3_uses_hindi_tts_fallback(self, mocked_tts):
        from unittest.mock import patch as mock_patch
        mocked_tts.return_value.write_to_fp.side_effect = lambda output: output.write(b"fake-mp3")
        with mock_patch.dict("sys.modules", {"edge_tts": None}):
            audio = make_voiceover_mp3("नमस्ते दुनिया")
        self.assertEqual(audio, b"fake-mp3")
        mocked_tts.assert_called_once_with(text="नमस्ते दुनिया", lang="hi", slow=False)

    def test_srt_uses_exact_audio_duration_when_supplied(self):
        srt = build_srt_captions({"scenes": []}, script="पहला वाक्य। दूसरा वाक्य।", total_duration=60)
        final_entry = srt.strip().split("\n\n")[-1]
        final_end = final_entry.splitlines()[1].split(" --> ")[1]
        self.assertEqual(final_end, "00:01:00,000")

    def test_ken_burns_zoom_is_bounded_and_progressive(self):
        self.assertAlmostEqual(ken_burns_scale(0, 4), 1.0)
        self.assertGreater(ken_burns_scale(2, 4), 1.0)
        self.assertAlmostEqual(ken_burns_scale(4, 4), 1.045)
        self.assertAlmostEqual(ken_burns_scale(8, 4), 1.045)

    def test_thumbnail_is_a_valid_jpeg(self):
        from PIL import ImageFont
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        with patch("media_engine._font", side_effect=lambda size: ImageFont.truetype(font_path, size)):
            image = make_thumbnail("A simple story thumbnail")
        self.assertTrue(image.startswith(bytes([255, 216])))
        self.assertGreater(len(image), 1000)


class ProductionValidationTests(unittest.TestCase):
    def test_flags_missing_approval_and_visual_prompts(self):
        from production_checks import validate_production
        narration = " ".join(["कहानी"] * 120)
        checks = validate_production(narration,
            {"scenes": [{"voiceover": narration, "visual_prompt": "", "motion_prompt": "slow pan"}]},
            images=[{"license": "CC BY"}], sources=[{"href": "https://example.com"}])
        by_name = {item["name"]: item for item in checks}
        self.assertEqual(by_name["COMMANDER approval"]["level"], "error")
        self.assertEqual(by_name["Visual prompts"]["level"], "warning")
        self.assertEqual(by_name["Scene narration"]["level"], "pass")

    def test_script_edit_invalidates_previous_commander_approval(self):
        from production_checks import validate_production
        original = " ".join(["पुरानी"] * 120)
        edited = " ".join(["नई"] * 120)
        checks = validate_production(edited,
            {"scenes": [{"voiceover": edited, "visual_prompt": "frame", "motion_prompt": "pan"}]},
            images=[{"license": "CC BY"}], sources=[{"href": "https://example.com"}],
            commander_approved=True, video=None, approved_script=original)
        approval = next(item for item in checks if item["name"] == "COMMANDER approval")
        self.assertEqual(approval["level"], "error")
        self.assertIn("changed after approval", approval["detail"])

    def test_detects_stale_scene_text_even_when_word_counts_match(self):
        from production_checks import validate_production
        script = " ".join(["नई"] * 120)
        old_scene_text = " ".join(["पुरानी"] * 120)
        checks = validate_production(script,
            {"scenes": [{"voiceover": old_scene_text, "visual_prompt": "frame", "motion_prompt": "pan"}]},
            images=[{"license": "CC BY"}], sources=[{"href": "https://example.com"}])
        alignment = next(item for item in checks if item["name"] == "Script/storyboard alignment")
        self.assertEqual(alignment["level"], "warning")

    def test_checks_every_scene_slot_and_usable_source_url(self):
        from production_checks import validate_production
        narration = " ".join(["कहानी"] * 120)
        storyboard = {"scenes": [
            {"voiceover": narration, "visual_prompt": "frame", "motion_prompt": "pan"},
            {"voiceover": narration, "visual_prompt": "frame", "motion_prompt": "pan"}
        ]}
        checks = validate_production(narration, storyboard, images=[{"license": "CC BY"}],
            sources=[{"href": "not-a-url"}])
        by_name = {item["name"]: item for item in checks}
        self.assertIn("2", by_name["Scene visuals"]["detail"])
        self.assertEqual(by_name["Research sources"]["level"], "warning")

    def test_passes_complete_approved_package(self):
        from production_checks import validate_production
        narration = " ".join(["कहानी"] * 120)
        checks = validate_production(narration,
            {"scenes": [{"voiceover": narration.replace(" ", "\n"), "visual_prompt": "Detailed frame", "motion_prompt": "Slow push"}]},
            images=[{"license": "CC BY"}], sources=[{"href": "https://example.com"}],
            commander_approved=True, video=b"mp4")
        self.assertFalse([item for item in checks if item["level"] == "error"])
        self.assertEqual(len([item for item in checks if item["level"] == "pass"]), 11)

if __name__ == "__main__":
    unittest.main()

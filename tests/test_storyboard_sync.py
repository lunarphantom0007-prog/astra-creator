import unittest

from storyboard_sync import sync_storyboard_narration


class StoryboardSyncTests(unittest.TestCase):
    def test_sync_preserves_visual_metadata_and_exact_script(self):
        storyboard = {"scenes": [
            {"voiceover": "पुराना वाक्य।", "visual_prompt": "fort", "motion_prompt": "pan"},
            {"voiceover": "दूसरा वाक्य।", "visual_prompt": "river", "motion_prompt": "wind"},
            {"voiceover": "तीसरा वाक्य।", "visual_prompt": "temple", "motion_prompt": "light"},
        ]}
        script = "पहला नया वाक्य। दूसरा नया वाक्य। तीसरा नया वाक्य। चौथा नया वाक्य।"
        synced = sync_storyboard_narration(storyboard, script)
        joined = " ".join(scene["voiceover"] for scene in synced["scenes"])
        self.assertEqual(joined, script)
        self.assertEqual(len(synced["scenes"]), 3)
        self.assertEqual(synced["scenes"][0]["visual_prompt"], "fort")
        self.assertEqual(synced["scenes"][1]["motion_prompt"], "wind")

    def test_more_scenes_than_sentences_removes_empty_slots(self):
        storyboard = {"scenes": [{"visual_prompt": str(i)} for i in range(5)]}
        synced = sync_storyboard_narration(storyboard, "एक वाक्य। दो वाक्य।")
        self.assertEqual(len(synced["scenes"]), 2)
        self.assertEqual([s["voiceover"] for s in synced["scenes"]], ["एक वाक्य।", "दो वाक्य।"])

    def test_empty_script_returns_empty_storyboard(self):
        self.assertEqual(sync_storyboard_narration({"scenes": [{"visual_prompt": "x"}]}, "  "), {"scenes": []})


if ( __name__ == "__main__"):
    unittest.main()

import io
import unittest
import wave

from media_engine import make_original_music_bed


class OriginalMusicTests(unittest.TestCase):
    def test_music_bed_is_valid_wav_and_nonempty(self):
        data = make_original_music_bed(2.0, "cinematic mystery", 3)
        self.assertTrue(data.startswith(b"RIFF"))
        with wave.open(io.BytesIO(data), "rb") as audio:
            self.assertEqual(audio.getframerate(), 22050)
            self.assertEqual(audio.getnchannels(), 1)
            self.assertGreater(audio.getnframes(), 0)

    def test_music_bed_duration_is_close_to_requested(self):
        data = make_original_music_bed(1.5, "devotional", 2)
        with wave.open(io.BytesIO(data), "rb") as audio:
            duration = audio.getnframes() / audio.getframerate()
        self.assertAlmostEqual(duration, 1.5, delta=0.01)


if __name__ == "__main__":
    unittest.main()

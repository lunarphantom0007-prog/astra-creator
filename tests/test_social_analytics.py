import unittest
from social_analytics import summarize_analytics_csv

class SocialAnalyticsTests(unittest.TestCase):
    def test_summarizes_common_metrics_and_rates(self):
        csv_data = """Title,Views,Likes,Comments,Shares,Saves,Followers Gained
A,1000,100,10,20,30,5
B,500,25,5,10,15,2
"""
        result = summarize_analytics_csv(csv_data)
        self.assertEqual(result["totals"]["views"], 1500)
        self.assertEqual(result["totals"]["shares"], 30)
        self.assertEqual(result["totals"]["engagement_rate_pct"], 14.33)
        self.assertEqual(result["top_posts"][0]["title"], "A")

    def test_accepts_reach_instead_of_views(self):
        result = summarize_analytics_csv("Post,Reach,Likes\nA,200,20\n")
        self.assertEqual(result["totals"]["engagement_rate_pct"], 10.0)

    def test_parses_abbreviated_counts_and_average_retention(self):
        result = summarize_analytics_csv('Title,Views,Average Watch Time,Retention\nA,1.5K,0:30,70%\nB,500,0:20,50%\n')
        self.assertEqual(result["totals"]["views"], 2000)
        self.assertEqual(result["totals"]["avg_watch_seconds"], 25.0)
        self.assertEqual(result["totals"]["avg_retention_pct"], 60.0)

    def test_parses_hour_minute_second_watch_duration(self):
        result = summarize_analytics_csv('Title,Views,Average View Duration\nA,100,0:01:05\n')
        self.assertEqual(result["totals"]["avg_watch_seconds"], 65.0)

    def test_included_demo_csv_is_parseable(self):
        from pathlib import Path
        sample = Path(__file__).resolve().parents[1] / "sample_data" / "social_analytics_demo.csv"
        result = summarize_analytics_csv(sample.read_bytes())
        self.assertEqual(result["totals"]["posts_analysed"], 4)
        self.assertGreater(result["totals"]["views"], 0)

    def test_rejects_missing_metric_columns(self):
        with self.assertRaisesRegex(ValueError, "views, reach"):
            summarize_analytics_csv("title,caption\nA,hello\n")

    def test_rejects_empty_csv(self):
        with self.assertRaisesRegex(ValueError, "non-empty"):
            summarize_analytics_csv("")

if __name__ == "__main__":
    unittest.main()

import unittest, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from cron_clash import analyze_24h_collisions

class TestCronClash(unittest.TestCase):
    def test_dst_spring_forward_skip_and_duration_overlap(self):
        jobs = [
            {"name": "dst-victim", "cron": "30 2 * * *", "duration_min": 10},
            {"name": "j1", "cron": "0 4 * * *", "duration_min": 20},
            {"name": "j2", "cron": "10 4 * * *", "duration_min": 15},
        ]
        rep = analyze_24h_collisions(jobs, date_str="2026-03-08", tz_name="America/New_York")
        self.assertTrue(any(a["type"] == "SPRING_FORWARD_SKIPPED" and a["job"] == "dst-victim" for a in rep["dst_anomalies"]))
        self.assertEqual(rep["max_concurrency"], 2)
        self.assertGreaterEqual(len(rep["suggestions"]), 1)

if __name__ == "__main__":
    unittest.main()

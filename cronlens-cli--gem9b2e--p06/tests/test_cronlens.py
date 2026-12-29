import unittest
from datetime import datetime
import cronlens


class TestCronLens(unittest.TestCase):
    def test_stampede_detection_and_macros(self):
        tab = (
            "0 * * * * /usr/bin/backup\n"
            "*/15 * * * * /usr/bin/metrics\n"
            "@hourly /usr/bin/cleanup\n"
        )
        rep = cronlens.analyze_crontab(tab, datetime(2026, 12, 30, 0, 0), hours=6)
        self.assertEqual(rep["job_count"], 3)
        self.assertTrue(len(rep["stampede_hotspots"]) >= 1)
        self.assertEqual(rep["stampede_hotspots"][0]["concurrent_jobs"], 3)

    def test_dow_7_and_range_5_to_7(self):
        self.assertEqual(cronlens.parse_field("7", 0, 6, is_dow=True), [0])
        self.assertEqual(cronlens.parse_field("7-7", 0, 6, is_dow=True), [0])
        self.assertEqual(cronlens.parse_field("5-7", 0, 6, is_dow=True), [0, 5, 6])

    def test_posix_dom_dow_or_semantics(self):
        # 15th of month OR Monday (1)
        fires = cronlens.next_fires("0 0 15 * 1", datetime(2026, 12, 30, 0, 0), count=3)
        dates = [d.strftime("%Y-%m-%d") for d in fires]
        # 2027-01-04 (Mon), 2027-01-11 (Mon), 2027-01-15 (Fri)
        self.assertEqual(dates, ["2027-01-04", "2027-01-11", "2027-01-15"])


if __name__ == "__main__":
    unittest.main()

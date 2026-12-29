import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cron_auditor import parse_crontab, audit_schedule


class TestCronAuditorV2(unittest.TestCase):
    def test_step_with_numeric_base_names_and_macros(self):
        tab = "10/5 * * * * /bin/step\n0 9 * JAN MON /bin/mon\n@daily /bin/daily\n"
        jobs = parse_crontab(tab)
        self.assertEqual(len(jobs), 3)
        self.assertEqual(sorted(jobs[0].minutes), [10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
        self.assertEqual(jobs[1].months, {1})
        self.assertEqual(jobs[1].dows, {1})
        self.assertEqual(jobs[2].hours, {0})

    def test_unique_jitter_across_25_colliding_jobs(self):
        tab = "\n".join(f"0 * * * * /bin/job{i}" for i in range(25))
        jobs = parse_crontab(tab)
        rep = audit_schedule(jobs, datetime(2026, 5, 1, 0, 0, tzinfo=timezone.utc), hours=2)
        offs = [r["recommended_minute_offset"] for r in rep["jitter_recommendations"]]
        self.assertEqual(len(offs), 24)
        self.assertEqual(len(set(offs)), 24, "All 24 jitter recommendations must be unique")


if __name__ == "__main__":
    unittest.main()

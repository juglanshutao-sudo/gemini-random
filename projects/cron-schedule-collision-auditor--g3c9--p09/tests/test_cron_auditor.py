import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cron_auditor import parse_crontab, audit_schedule


SAMPLE_CRONTAB = """
CRON_TZ=America/New_York
30 2 * * * /usr/local/bin/nightly-billing
0 * * * * /usr/local/bin/hourly-sync
0 * * * * /usr/local/bin/hourly-metrics
0 * * * * /usr/local/bin/hourly-cleanup
"""


class TestCronAuditor(unittest.TestCase):
    def test_detects_spring_forward_skip_and_collisions(self):
        jobs = parse_crontab(SAMPLE_CRONTAB)
        # US Spring Forward 2026-03-08 02:00 EST -> 03:00 EDT (07:00 UTC)
        start = datetime(2026, 3, 8, 5, 0, tzinfo=timezone.utc)
        rep = audit_schedule(jobs, start, hours=6)
        self.assertGreater(rep["collision_count"], 0)
        self.assertEqual(rep["max_concurrency"], 3)
        hazard_types = {h["type"] for h in rep["dst_hazards"]}
        self.assertIn("DST_SPRING_FORWARD_SKIPPED", hazard_types)

    def test_detects_fallback_ambiguous_fold(self):
        jobs = parse_crontab("CRON_TZ=America/New_York\n30 1 * * * /usr/local/bin/payroll\n")
        # US Fall Back 2026-11-01 01:30 occurs twice (EDT fold=0, EST fold=1)
        start = datetime(2026, 11, 1, 4, 0, tzinfo=timezone.utc)
        rep = audit_schedule(jobs, start, hours=4)
        hazard_types = {h["type"] for h in rep["dst_hazards"]}
        self.assertIn("DST_FALLBACK_AMBIGUOUS_FOLD", hazard_types)


if __name__ == "__main__":
    unittest.main()

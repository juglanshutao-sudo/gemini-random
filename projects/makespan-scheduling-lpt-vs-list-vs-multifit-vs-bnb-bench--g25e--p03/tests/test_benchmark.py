import unittest
from src.benchmark import (
    generate_graham_worst_lpt,
    schedule_exact_bnb,
    schedule_list,
    schedule_lpt,
    schedule_multifit,
)


class TestSchedulingBenchmarkV2(unittest.TestCase):
    def test_graham_worst_case_ratio_and_proven_optimal(self):
        jobs = generate_graham_worst_lpt(4)
        opt, nodes, proven = schedule_exact_bnb(jobs, 4)
        self.assertTrue(proven)
        self.assertGreater(nodes, 0)
        lpt = schedule_lpt(jobs, 4)
        mf = schedule_multifit(jobs, 4)
        self.assertAlmostEqual(lpt / opt, 4 / 3 - 1 / 12, places=6)
        self.assertLessEqual(mf / opt, 1.22)

    def test_floating_point_jobs_and_list_bound(self):
        jobs = [3.1415926, 2.7182818, 1.4142135, 5.5, 4.2, 2.9, 1.1, 3.8]
        opt, _, proven = schedule_exact_bnb(jobs, 3)
        self.assertTrue(proven)
        self.assertLessEqual(schedule_list(jobs, 3) / opt, 2.0 - 1.0 / 3.0 + 1e-6)
        self.assertGreaterEqual(schedule_lpt(jobs, 3), opt - 1e-9)


if __name__ == "__main__":
    unittest.main()

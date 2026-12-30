import unittest
from src.benchmark import generate_graham_worst_lpt, schedule_lpt, schedule_multifit, schedule_exact_bnb


class TestMakespanScheduling(unittest.TestCase):
    def test_graham_worst_case_ratio(self):
        jobs = generate_graham_worst_lpt(4)
        opt = schedule_exact_bnb(jobs, 4)
        lpt = schedule_lpt(jobs, 4)
        mf = schedule_multifit(jobs, 4)
        self.assertAlmostEqual(opt, 12.0, places=6)
        self.assertAlmostEqual(lpt / opt, 4.0 / 3.0 - 1.0 / 12.0, places=4)
        self.assertLessEqual(mf, lpt)


if __name__ == "__main__":
    unittest.main()

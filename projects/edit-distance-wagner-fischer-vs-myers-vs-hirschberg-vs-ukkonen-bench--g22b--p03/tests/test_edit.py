import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from edit_algos import generate_mutated_pair, hirschberg_align, rolling_dp, ukkonen_banded, wagner_fischer_full


class TestEditDistance(unittest.TestCase):
    def test_all_exact_solvers_agree(self):
        for rate in (0.0, 0.05, 0.30):
            a, b = generate_mutated_pair(50, edit_rate=rate, seed=9)
            wf = wagner_fischer_full(a, b)
            rd = rolling_dp(a, b)
            uk = ukkonen_banded(a, b)
            hd, al_a, al_b = hirschberg_align(a, b)
            self.assertEqual(wf, rd)
            self.assertEqual(wf, uk)
            self.assertEqual(wf, hd)
            self.assertEqual(al_a.replace("-", ""), a)
            self.assertEqual(al_b.replace("-", ""), b)
            self.assertEqual(sum(1 for x, y in zip(al_a, al_b) if x != y), wf)


if __name__ == "__main__":
    unittest.main()

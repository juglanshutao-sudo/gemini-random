import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tsp_algos import gen_tsp_coords, dist_matrix, held_karp_exact, mst_2approx, tsp_2opt, tsp_or_opt, tsp_simulated_annealing


class TestTSP(unittest.TestCase):
    def test_exact_and_heuristics(self):
        D = dist_matrix(gen_tsp_coords(11, seed=7))
        opt, t_opt = held_karp_exact(D)
        self.assertEqual(len(set(t_opt)), 11)
        m_len, _ = mst_2approx(D)
        self.assertLessEqual(m_len, 2.0 * opt + 1e-9)
        l2, _ = tsp_2opt(D)
        lo, _ = tsp_or_opt(D)
        lsa, _ = tsp_simulated_annealing(D, seed=1, steps=2000)
        self.assertGreaterEqual(l2 + 1e-9, opt)
        self.assertLessEqual(lo, l2 + 1e-9)
        self.assertLess(lo, 1.05 * opt)
        self.assertLess(lsa, 1.08 * opt)


if __name__ == "__main__":
    unittest.main()

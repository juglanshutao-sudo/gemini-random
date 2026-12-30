import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from vertex_cover import (
    is_valid_cover, vc_2approx_matching, vc_greedy_degree,
    vc_lp_nemhauser_trotter, vc_exact_branch_bound, gen_erdos_renyi
)

class TestVertexCover(unittest.TestCase):
    def test_all_solvers_valid_and_within_2x_opt(self):
        n, edges = gen_erdos_renyi(28, 0.2, 42)
        opt = vc_exact_branch_bound(n, edges)
        self.assertTrue(is_valid_cover(n, edges, opt))
        for fn in (vc_2approx_matching, vc_greedy_degree, vc_lp_nemhauser_trotter):
            cov = fn(n, edges)
            self.assertTrue(is_valid_cover(n, edges, cov))
            self.assertGreaterEqual(len(cov), len(opt))
            self.assertLessEqual(len(cov), 2 * len(opt))

if __name__ == "__main__":
    unittest.main()

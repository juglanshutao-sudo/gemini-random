import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from vertex_cover import (
    is_valid_cover, vc_2approx_matching, vc_greedy_degree,
    vc_lp_nemhauser_trotter, vc_exact_branch_bound,
    gen_erdos_renyi, gen_adversarial_greedy_trap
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

    def test_greedy_trap_traps_greedy_while_lp_is_exact(self):
        n, edges = gen_adversarial_greedy_trap(12)
        opt = vc_exact_branch_bound(n, edges)
        grd = vc_greedy_degree(n, edges)
        lp = vc_lp_nemhauser_trotter(n, edges)
        self.assertEqual(len(opt), 12)
        self.assertEqual(len(lp), 12)  # bipartite graph: Konig LP is exact!
        self.assertGreater(len(grd), len(opt))

if __name__ == "__main__":
    unittest.main()

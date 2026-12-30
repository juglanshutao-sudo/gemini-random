import random
import unittest
from src.methods import (
    generate_random_geometric_graph,
    steiner_dreyfus_wagner,
    steiner_kmb,
    steiner_mehlhorn,
    steiner_takahashi_matsuyama,
    verify_steiner_tree,
)


class TestSteinerTree(unittest.TestCase):
    def test_approx_bounds_and_validity(self):
        adj = generate_random_geometric_graph(24, 0.4, seed=101)
        terminals = [0, 4, 9, 14, 19, 23]
        opt = steiner_dreyfus_wagner(adj, terminals)
        for fn in (steiner_kmb, steiner_mehlhorn, steiner_takahashi_matsuyama):
            w, edges = fn(adj, terminals)
            self.assertTrue(verify_steiner_tree(24, edges, terminals))
            self.assertGreaterEqual(w, opt - 1e-9)
            self.assertLessEqual(w, 2.0 * opt + 1e-9)

    def test_exact_beats_mst_on_star_steiner_gadget(self):
        # 3 terminals at leaves of a star centered at non-terminal 3 (edges=1.0),
        # direct terminal-to-terminal edges have weight 1.9
        adj = [
            [(1, 1.9), (2, 1.9), (3, 1.0)],
            [(0, 1.9), (2, 1.9), (3, 1.0)],
            [(0, 1.9), (1, 1.9), (3, 1.0)],
            [(0, 1.0), (1, 1.0), (2, 1.0)],
        ]
        opt = steiner_dreyfus_wagner(adj, [0, 1, 2])
        self.assertAlmostEqual(opt, 3.0, places=9)


if __name__ == "__main__":
    unittest.main()

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from shortest_paths import (
    dijkstra,
    astar,
    bellman_ford,
    spfa,
    make_grid_graph,
    make_spfa_trap_graph,
    make_negative_weight_dag,
)


class TestShortestPaths(unittest.TestCase):
    def test_grid_exact_agreement_and_astar_pruning(self):
        n, adj, coords = make_grid_graph(24, seed=3)
        dst = n - 1
        d_dj, r_dj = dijkstra(n, adj, 0, dst)
        d_as, r_as = astar(n, adj, coords, 0, dst, metric="manhattan")
        d_bf, _ = bellman_ford(n, adj, 0)
        d_sp, _ = spfa(n, adj, 0)
        self.assertAlmostEqual(d_as, d_dj[dst], places=9)
        self.assertAlmostEqual(d_bf[dst], d_dj[dst], places=9)
        self.assertAlmostEqual(d_sp[dst], d_dj[dst], places=9)
        self.assertLess(r_as, r_dj)

    def test_spfa_trap_triggers_true_quadratic_blowup(self):
        n1, adj1 = make_spfa_trap_graph(40)
        n2, adj2 = make_spfa_trap_graph(160)
        d1_dj, _ = dijkstra(n1, adj1, 0)
        d1_sp, r1_sp = spfa(n1, adj1, 0)
        d2_dj, r2_dj = dijkstra(n2, adj2, 0)
        d2_sp, r2_sp = spfa(n2, adj2, 0)
        self.assertAlmostEqual(d1_dj[-1], d1_sp[-1], places=9)
        self.assertAlmostEqual(d2_dj[-1], d2_sp[-1], places=9)
        # Quadratic growth: 4x k should yield > 10x relaxations
        self.assertGreater(r2_sp, r1_sp * 10)
        self.assertGreater(r2_sp, r2_dj * 20)

    def test_negative_weight_dag_and_negative_cycle_detection(self):
        n, adj = make_negative_weight_dag(50, seed=5)
        d_bf, _ = bellman_ford(n, adj, 0)
        d_sp, _ = spfa(n, adj, 0)
        for a, b in zip(d_bf, d_sp):
            self.assertAlmostEqual(a, b, places=9)

        neg_adj = [[(1, 1.0)], [(2, -3.0)], [(0, 1.0)]]
        with self.assertRaises(ValueError):
            bellman_ford(3, neg_adj, 0)
        with self.assertRaises(ValueError):
            spfa(3, neg_adj, 0)


if __name__ == "__main__":
    unittest.main()

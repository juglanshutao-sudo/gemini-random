import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from shortest_paths import dijkstra, astar, bellman_ford, spfa, make_grid_graph, make_spfa_trap_graph


class TestShortestPaths(unittest.TestCase):
    def test_all_four_agree_on_grid(self):
        n, adj, coords, src, dst = make_grid_graph(12, seed=4)
        d1, _ = dijkstra(n, adj, src, dst)
        d2, _ = astar(n, adj, coords, src, dst)
        d3, _ = bellman_ford(n, adj, src)
        d4, _ = spfa(n, adj, src)
        self.assertAlmostEqual(d1[dst], d2[dst], places=9)
        self.assertAlmostEqual(d1[dst], d3[dst], places=9)
        self.assertAlmostEqual(d1[dst], d4[dst], places=9)

    def test_negative_weights_and_cycle_detection(self):
        adj = [[(1, 2.0), (2, 5.0)], [(2, -4.0)], []]
        d_bf, _ = bellman_ford(3, adj, 0)
        d_spfa, _ = spfa(3, adj, 0)
        self.assertAlmostEqual(d_bf[2], -2.0)
        self.assertAlmostEqual(d_spfa[2], -2.0)
        with self.assertRaises(ValueError):
            dijkstra(3, adj, 0)

        cyc = [[(1, 1.0)], [(2, -3.0)], [(0, 1.0)]]
        with self.assertRaises(ValueError):
            bellman_ford(3, cyc, 0)
        with self.assertRaises(ValueError):
            spfa(3, cyc, 0)

    def test_trap_graph_optimality(self):
        n, adj, src, dst = make_spfa_trap_graph(40)
        d1, _ = dijkstra(n, adj, src, dst)
        d2, _ = spfa(n, adj, src)
        self.assertAlmostEqual(d1[dst], d2[dst], places=9)


if __name__ == "__main__":
    unittest.main()

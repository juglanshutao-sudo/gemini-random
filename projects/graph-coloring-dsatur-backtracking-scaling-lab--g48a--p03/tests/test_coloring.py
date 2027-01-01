import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from coloring_algos import greedy_sequential, welsh_powell, dsatur_heuristic, dsatur_exact_bnb, verify_coloring


class TestGraphColoring(unittest.TestCase):
    def test_petersen_graph_chromatic_3(self):
        edges = [
            (0,1),(1,2),(2,3),(3,4),(4,0),
            (5,7),(7,9),(9,6),(6,8),(8,5),
            (0,5),(1,6),(2,7),(3,8),(4,9),
        ]
        adj = [set() for _ in range(10)]
        for u, v in edges:
            adj[u].add(v); adj[v].add(u)
        k_ex, c_ex, opt, nodes = dsatur_exact_bnb(adj)
        self.assertEqual(k_ex, 3)
        self.assertTrue(opt)
        self.assertGreater(nodes, 0)
        self.assertTrue(verify_coloring(adj, c_ex))

    def test_bipartite_crown_and_self_loop_rejected(self):
        adj = [set() for _ in range(8)]
        for i in range(4):
            for j in range(4):
                if i != j:
                    u, v = 2 * i, 2 * j + 1
                    adj[u].add(v); adj[v].add(u)
        self.assertEqual(greedy_sequential(adj)[0], 4)
        self.assertEqual(dsatur_heuristic(adj)[0], 2)
        k_ex, _, opt, _ = dsatur_exact_bnb(adj)
        self.assertEqual(k_ex, 2)
        self.assertTrue(opt)
        for fn in (greedy_sequential, welsh_powell, dsatur_heuristic, dsatur_exact_bnb):
            with self.assertRaises(ValueError):
                fn([{0}])

    def test_empty_graph(self):
        self.assertEqual(dsatur_exact_bnb([]), (0, [], True, 0))


if __name__ == "__main__":
    unittest.main()

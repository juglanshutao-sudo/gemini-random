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
            adj[u].add(v)
            adj[v].add(u)
        k_ex, c_ex = dsatur_exact_bnb(adj)
        self.assertEqual(k_ex, 3)
        self.assertTrue(verify_coloring(adj, c_ex))
        for fn in (greedy_sequential, welsh_powell, dsatur_heuristic):
            k, c = fn(adj)
            self.assertGreaterEqual(k, 3)
            self.assertTrue(verify_coloring(adj, c))

    def test_bipartite_crown_breaks_bad_greedy_order(self):
        # Crown graph S_4^0: bipartite (chi=2), adversarial ordering forces greedy to use 4 colors
        adj = [set() for _ in range(8)]
        for i in range(4):
            for j in range(4):
                if i != j:
                    u, v = 2 * i, 2 * j + 1
                    adj[u].add(v)
                    adj[v].add(u)
        kg, cg = greedy_sequential(adj)
        kd, cd = dsatur_heuristic(adj)
        ke, ce = dsatur_exact_bnb(adj)
        self.assertEqual(kg, 4)
        self.assertEqual(kd, 2)
        self.assertEqual(ke, 2)
        self.assertTrue(verify_coloring(adj, cg) and verify_coloring(adj, cd) and verify_coloring(adj, ce))

    def test_empty_graph(self):
        self.assertEqual(dsatur_exact_bnb([]), (0, []))


if __name__ == "__main__":
    unittest.main()

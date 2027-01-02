import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from centrality import pagerank, katz_centrality, brandes_betweenness, harmonic_closeness

class TestCentrality(unittest.TestCase):
    def test_star_katz_exact_and_edge_cases(self):
        adj = [[1, 2, 3, 4, 5], [0], [0], [0], [0], [0]]
        for fn in (pagerank, katz_centrality, brandes_betweenness, harmonic_closeness):
            self.assertEqual(int(np.argmax(fn(adj))), 0)
        # Verify Katz matches exact (I - alpha A^T)^{-1} 1
        alpha = 0.1
        A = np.zeros((6, 6))
        for u, nbrs in enumerate(adj):
            for v in nbrs: A[u, v] = 1.0
        exact = np.linalg.solve(np.eye(6) - alpha * A.T, np.ones(6))
        exact /= np.linalg.norm(exact)
        self.assertTrue(np.allclose(katz_centrality(adj, alpha=alpha), exact, atol=1e-7))
        # Empty graph and duplicate edges
        self.assertEqual(len(pagerank([])), 0)
        adj_dup = [[1, 1, 2], [0, 0], [0]]
        self.assertAlmostEqual(brandes_betweenness(adj_dup, normalized=False)[0], 1.0, places=6)

if __name__ == "__main__":
    unittest.main()

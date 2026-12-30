import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from centrality import pagerank, katz_centrality, brandes_betweenness, harmonic_closeness

class TestCentrality(unittest.TestCase):
    def test_star_graph_center_dominates(self):
        adj = [[1, 2, 3, 4, 5], [0], [0], [0], [0], [0]]
        for fn in (pagerank, katz_centrality, brandes_betweenness, harmonic_closeness):
            sc = fn(adj)
            self.assertEqual(int(np.argmax(sc)), 0)
        self.assertAlmostEqual(float(np.sum(pagerank(adj))), 1.0, places=6)

if __name__ == "__main__":
    unittest.main()

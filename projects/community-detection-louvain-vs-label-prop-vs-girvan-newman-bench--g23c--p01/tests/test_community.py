import unittest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from community_algos import (
    generate_sbm, modularity, nmi_score,
    louvain_detect, label_propagation_detect, girvan_newman_detect, spectral_modularity_detect,
)

class TestCommunityV2(unittest.TestCase):
    def test_clear_sbm_all_k_free(self):
        adj, y = generate_sbm([12, 12, 12], 0.65, 0.02, seed=42)
        for fn in (louvain_detect, label_propagation_detect, girvan_newman_detect, spectral_modularity_detect):
            pred = fn(adj)
            self.assertGreater(nmi_score(y, pred), 0.75)
            self.assertGreater(modularity(adj, pred), 0.45)

    def test_modularity_single_community_is_zero(self):
        adj, _ = generate_sbm([10, 10], 0.7, 0.05, seed=7)
        self.assertAlmostEqual(modularity(adj, [0] * 20), 0.0, places=10)

    def test_nmi_symmetry_and_zero_on_collapse(self):
        y = [0] * 10 + [1] * 10
        self.assertEqual(nmi_score(y, [0] * 20), 0.0)
        self.assertAlmostEqual(nmi_score(y, [1] * 10 + [0] * 10), 1.0, places=10)

    def test_empty_graph(self):
        for fn in (louvain_detect, label_propagation_detect, girvan_newman_detect, spectral_modularity_detect):
            self.assertEqual(fn([]), [])

if __name__ == "__main__":
    unittest.main()

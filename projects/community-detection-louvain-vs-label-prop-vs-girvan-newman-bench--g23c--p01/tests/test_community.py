import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from community_algos import generate_sbm, nmi_score, modularity, louvain_detect, label_propagation_detect, girvan_newman_detect, spectral_modularity_detect

class TestCommunity(unittest.TestCase):
    def test_clear_sbm_recovery(self):
        adj, y = generate_sbm(12, 3, 0.65, 0.02, seed=42)
        for pred in (louvain_detect(adj, seed=1), label_propagation_detect(adj, seed=1), girvan_newman_detect(adj, max_splits=5), spectral_modularity_detect(adj, k=3, seed=1)):
            self.assertGreater(nmi_score(y, pred), 0.75)
            self.assertGreater(modularity(adj, pred), 0.40)

if __name__ == "__main__":
    unittest.main()

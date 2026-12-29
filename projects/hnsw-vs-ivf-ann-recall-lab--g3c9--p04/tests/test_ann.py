import json
import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ann_indexes import make_clustered_dataset, ExactBruteForce, IVFFlat, LSHRandomHyperplane, HNSWGraph


class TestANNIndexesV2(unittest.TestCase):
    def test_exact_k_equals_n_and_ivf_full_nprobe(self):
        base, _ = make_clustered_dataset(n_base=16, n_queries=2, dim=8, n_clusters=4, seed=3)
        ex = ExactBruteForce(base)
        idx, ev = ex.search(base[0], k=16)
        self.assertEqual(len(idx), 16)
        ivf = IVFFlat(base, nlist=4, n_iter=6, seed=3)
        pred, ivf_ev = ivf.search(base[0], k=5, nprobe=4)
        self.assertEqual(ivf_ev, 4 + 16, "nprobe==nlist must scan all lists without nlist-1 cap")
        self.assertEqual(len(pred), 5)

    def test_lsh_charges_hyperplane_dot_products(self):
        base, queries = make_clustered_dataset(n_base=100, n_queries=5, dim=16, n_clusters=5, seed=9)
        lsh = LSHRandomHyperplane(base, num_tables=8, bits=6, seed=9)
        _, ev = lsh.search(queries[0], k=5)
        self.assertGreaterEqual(ev, 8 * 6)

    def test_hnsw_high_recall(self):
        base, queries = make_clustered_dataset(n_base=600, n_queries=20, dim=32, n_clusters=12, seed=11)
        ex = ExactBruteForce(base)
        hnsw = HNSWGraph(base, M=12, ef_construction=40, seed=11)
        recs = [len(set(ex.search(q, 10)[0]) & set(hnsw.search(q, 10, ef_search=64)[0])) / 10.0 for q in queries]
        self.assertGreater(sum(recs) / len(recs), 0.90)


if __name__ == "__main__":
    unittest.main()

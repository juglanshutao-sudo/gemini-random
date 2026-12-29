import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ann_indexes import make_clustered_dataset, ExactBruteForce, IVFFlat, LSHRandomHyperplane, HNSWGraph


class TestANNIndexes(unittest.TestCase):
    def test_hnsw_high_recall_with_far_fewer_evals(self):
        base, queries = make_clustered_dataset(n_base=800, n_queries=25, dim=32, n_clusters=16, seed=11)
        ex = ExactBruteForce(base)
        hnsw = HNSWGraph(base, M=12, ef_construction=40, seed=11)
        recs, evals = [], []
        for q in queries:
            tr, _ = ex.search(q, 10)
            pr, ev = hnsw.search(q, 10, ef_search=64)
            recs.append(len(set(tr.tolist()) & set(pr.tolist())) / 10.0)
            evals.append(ev)
        self.assertGreater(sum(recs) / len(recs), 0.90)
        self.assertLess(sum(evals) / len(evals), 600)

    def test_ivf_monotonic_recall(self):
        base, queries = make_clustered_dataset(n_base=600, n_queries=20, dim=32, n_clusters=12, seed=5)
        ex = ExactBruteForce(base)
        ivf = IVFFlat(base, nlist=16, n_iter=10, seed=5)
        r1 = sum(len(set(ex.search(q, 10)[0]) & set(ivf.search(q, 10, nprobe=1)[0])) / 10.0 for q in queries) / len(queries)
        r8 = sum(len(set(ex.search(q, 10)[0]) & set(ivf.search(q, 10, nprobe=8)[0])) / 10.0 for q in queries) / len(queries)
        self.assertGreaterEqual(r8, r1)

    def test_results_artifacts(self):
        res = Path(__file__).resolve().parent.parent / "results"
        self.assertTrue((res / "ann_pareto.png").exists())
        data = json.loads((res / "metrics.json").read_text())
        self.assertGreaterEqual(len(data["results"]), 15)


if __name__ == "__main__":
    unittest.main()

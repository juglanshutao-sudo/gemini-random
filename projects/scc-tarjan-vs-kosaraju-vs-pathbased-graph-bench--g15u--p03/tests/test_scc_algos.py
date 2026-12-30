import random
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from scc_algos import build_directed_adj, canonical_partition, gabow_scc_adj, kosaraju_scc_adj, tarjan_scc_adj, verify_condensation_dag


class TestSccAlgos(unittest.TestCase):
    def test_clrs_directed_graph(self):
        edges = [(0, 1), (1, 2), (2, 0), (1, 3), (3, 4), (4, 5), (5, 3), (5, 6)]
        adj = build_directed_adj(7, edges)
        expected = [(0, 1, 2), (3, 4, 5), (6,)]
        for fn in [tarjan_scc_adj, kosaraju_scc_adj, gabow_scc_adj]:
            sccs = fn(7, adj)
            self.assertEqual(canonical_partition(sccs), expected)
            self.assertTrue(verify_condensation_dag(7, adj, sccs))

    def test_long_chain_no_recursion_error(self):
        n = 3000
        edges = [(i, (i + 1) % n) for i in range(n)]
        adj = build_directed_adj(n, edges)
        for fn in [tarjan_scc_adj, kosaraju_scc_adj, gabow_scc_adj]:
            sccs = fn(n, adj)
            self.assertEqual(len(sccs), 1)
            self.assertEqual(len(sccs[0]), n)

    def test_random_parity(self):
        for seed in range(5):
            rng = random.Random(seed)
            n = 60
            edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(150)]
            adj = build_directed_adj(n, edges)
            p1 = canonical_partition(tarjan_scc_adj(n, adj))
            p2 = canonical_partition(kosaraju_scc_adj(n, adj))
            p3 = canonical_partition(gabow_scc_adj(n, adj))
            self.assertEqual(p1, p2)
            self.assertEqual(p2, p3)


if __name__ == "__main__":
    unittest.main()

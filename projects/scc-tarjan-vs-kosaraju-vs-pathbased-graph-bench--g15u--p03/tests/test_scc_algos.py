import sys
from pathlib import Path
import random
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from scc_algos import (
    build_directed_adj,
    tarjan_scc_adj,
    kosaraju_scc_adj,
    gabow_scc_adj,
    canonical_partition,
    verify_condensation_dag,
)


def floyd_warshall_scc_oracle(n: int, adj):
    reach = [[False] * n for _ in range(n)]
    for u in range(n):
        reach[u][u] = True
        for v in adj[u]:
            reach[u][v] = True
    for k in range(n):
        for i in range(n):
            if reach[i][k]:
                for j in range(n):
                    if reach[k][j]:
                        reach[i][j] = True
    seen = [False] * n
    comps = []
    for u in range(n):
        if not seen[u]:
            c = [v for v in range(n) if reach[u][v] and reach[v][u]]
            for v in c:
                seen[v] = True
            comps.append(c)
    return canonical_partition(comps)


class TestSccAlgos(unittest.TestCase):
    def test_exact_oracle_parity_on_random_graphs(self):
        rng = random.Random(2026)
        for _ in range(25):
            n = 14
            edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(28)]
            adj = build_directed_adj(n, edges)
            expected = floyd_warshall_scc_oracle(n, adj)
            for fn in (tarjan_scc_adj, kosaraju_scc_adj, gabow_scc_adj):
                out = fn(n, adj)
                self.assertEqual(canonical_partition(out), expected)
                self.assertTrue(verify_condensation_dag(n, adj, out))

    def test_degenerate_graphs(self):
        for n, edges, expected_cnt in [
            (0, [], 0),
            (1, [], 1),
            (1, [(0, 0)], 1),
            (5, [], 5),
            (5, [(0, 1), (1, 2), (2, 3), (3, 4)], 5),
            (4, [(i, j) for i in range(4) for j in range(4) if i != j], 1),
        ]:
            adj = build_directed_adj(n, edges)
            for fn in (tarjan_scc_adj, kosaraju_scc_adj, gabow_scc_adj):
                out = fn(n, adj)
                self.assertEqual(len(out), expected_cnt)
                self.assertTrue(verify_condensation_dag(n, adj, out))

    def test_deep_cycle_iterative_no_recursion_error(self):
        n = 3500
        edges = [(i, (i + 1) % n) for i in range(n)]
        adj = build_directed_adj(n, edges)
        for fn in (tarjan_scc_adj, kosaraju_scc_adj, gabow_scc_adj):
            out = fn(n, adj)
            self.assertEqual(len(out), 1)
            self.assertEqual(len(out[0]), n)


if __name__ == "__main__":
    unittest.main()

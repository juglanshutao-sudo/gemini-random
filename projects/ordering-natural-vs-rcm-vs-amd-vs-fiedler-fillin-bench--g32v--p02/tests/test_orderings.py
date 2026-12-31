import unittest
import numpy as np
from src.orderings import (
    adj_from_edges, order_natural, order_rcm, order_min_degree, order_fiedler,
    evaluate_ordering, graph_grid_chords, graph_scale_free_ba,
)


class TestOrderings(unittest.TestCase):
    def test_valid_permutations_and_fill_reduction(self):
        adj = graph_grid_chords(8, 4, 11)
        nat = evaluate_ordering(adj, order_natural(adj))
        rcm = evaluate_ordering(adj, order_rcm(adj))
        md = evaluate_ordering(adj, order_min_degree(adj))
        fd = evaluate_ordering(adj, order_fiedler(adj))
        self.assertLess(rcm["bandwidth"], nat["bandwidth"])
        self.assertLess(md["chol_nnz"], nat["chol_nnz"])
        self.assertLess(md["chol_flops"], nat["chol_flops"])
        self.assertLess(fd["envelope"], nat["envelope"])

    def test_empty_and_disconnected_graphs(self):
        self.assertEqual(evaluate_ordering([], [])["chol_nnz"], 0)
        adj = adj_from_edges(6, [(0, 1), (1, 2), (3, 4)])
        for fn in (order_natural, order_rcm, order_min_degree, order_fiedler):
            perm = fn(adj)
            self.assertEqual(sorted(perm), list(range(6)))
            res = evaluate_ordering(adj, perm)
            self.assertGreaterEqual(res["chol_nnz"], 6)

    def test_symbolic_matches_numerical_cholesky_nnz(self):
        adj = graph_grid_chords(5, 3, 7)
        n = len(adj)
        A = np.eye(n) * 20.0
        for u in range(n):
            for v in adj[u]:
                A[u, v] = -1.0
        for fn in (order_natural, order_rcm, order_min_degree, order_fiedler):
            perm = fn(adj)
            sym = evaluate_ordering(adj, perm)["chol_nnz"]
            P = A[np.ix_(perm, perm)]
            L = np.linalg.cholesky(P)
            num_nnz = int(np.sum(np.abs(np.tril(L)) > 1e-12))
            self.assertEqual(sym, num_nnz)


if __name__ == "__main__":
    unittest.main()

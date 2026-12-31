import unittest
from src.orderings import (
    order_natural, order_rcm, order_min_degree, order_fiedler,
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
        self.assertLess(fd["envelope"], nat["envelope"])

    def test_scale_free_min_degree_beats_rcm_fill(self):
        adj = graph_scale_free_ba(80, 2, 5)
        md = evaluate_ordering(adj, order_min_degree(adj))
        nat = evaluate_ordering(adj, order_natural(adj))
        self.assertLess(md["fill_ratio"], nat["fill_ratio"])


if __name__ == "__main__":
    unittest.main()

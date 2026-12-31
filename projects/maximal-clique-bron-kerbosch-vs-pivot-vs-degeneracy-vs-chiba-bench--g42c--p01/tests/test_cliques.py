import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cliques import bk_bitmask_chiba_order, bk_degeneracy_pivot, bk_naive, bk_tomita_pivot, make_undirected_graph


class TestCliques(unittest.TestCase):
    def test_all_variants_match(self):
        adj = make_undirected_graph(24, 0.4, seed=5)
        c1, _ = bk_naive(adj)
        c2, _ = bk_tomita_pivot(adj)
        c3, _ = bk_degeneracy_pivot(adj)
        c4, _ = bk_bitmask_chiba_order(adj)
        self.assertEqual(c1, c2)
        self.assertEqual(c1, c3)
        self.assertEqual(c1, c4)


if __name__ == "__main__":
    unittest.main()

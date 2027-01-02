import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cliques import (
    bk_bitmask_degeneracy_pivot,
    bk_degeneracy_pivot,
    bk_naive,
    bk_tomita_pivot,
    make_clustered_graph,
    make_erdos_renyi_graph,
)


class TestMaximalCliques(unittest.TestCase):
    def test_all_four_agree(self):
        adj = make_erdos_renyi_graph(24, 0.4, seed=42)
        c1, _ = bk_naive(adj)
        c2, _ = bk_tomita_pivot(adj)
        c3, _ = bk_degeneracy_pivot(adj)
        c4, _ = bk_bitmask_degeneracy_pivot(adj)
        self.assertEqual(c1, c2)
        self.assertEqual(c1, c3)
        self.assertEqual(c1, c4)
        self.assertGreater(c1, 0)

    def test_empty_isolated_and_complete(self):
        for fn in (bk_naive, bk_tomita_pivot, bk_degeneracy_pivot, bk_bitmask_degeneracy_pivot):
            self.assertEqual(fn([])[0], 0)
            self.assertEqual(fn([set(), set(), set()])[0], 3)
            k4 = [{j for j in range(4) if j != i} for i in range(4)]
            self.assertEqual(fn(k4)[0], 1)

    def test_self_loops_sanitized(self):
        adj = [{0, 1}, {0, 1}]
        for fn in (bk_naive, bk_tomita_pivot, bk_degeneracy_pivot, bk_bitmask_degeneracy_pivot):
            self.assertEqual(fn(adj)[0], 1)

    def test_invalid_clustered_params(self):
        with self.assertRaises(ValueError):
            make_clustered_graph(10, 0, 0.5, 0.1, 0)
        with self.assertRaises(ValueError):
            make_erdos_renyi_graph(10, 1.5, 0)


if __name__ == "__main__":
    unittest.main()

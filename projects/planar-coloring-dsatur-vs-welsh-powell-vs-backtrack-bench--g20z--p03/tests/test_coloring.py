import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from coloring_algos import (
    welsh_powell_coloring,
    smallest_last_coloring,
    dsatur_coloring,
    exact_bnb_coloring,
    gen_crown_graph,
    gen_planar_delaunay,
    is_valid_coloring,
)


class TestColoringAlgos(unittest.TestCase):
    def test_crown_and_planar(self):
        crown = gen_crown_graph(6)
        opt_k, opt_c, ok, nodes = exact_bnb_coloring(crown, return_stats=True)
        self.assertTrue(ok)
        self.assertEqual(opt_k, 2)
        self.assertTrue(is_valid_coloring(crown, opt_c))
        for fn in (dsatur_coloring, smallest_last_coloring, welsh_powell_coloring):
            k, c = fn(crown)
            self.assertTrue(is_valid_coloring(crown, c))
            self.assertGreaterEqual(k, 2)

        gp = gen_planar_delaunay(30, 11)
        k_ds, c_ds = dsatur_coloring(gp)
        self.assertTrue(is_valid_coloring(gp, c_ds))
        self.assertLessEqual(k_ds, 6)

    def test_graph_validation(self):
        # Reject self-loop
        with self.assertRaises(ValueError):
            dsatur_coloring([{0}])
        # Reject asymmetric edge
        with self.assertRaises(ValueError):
            welsh_powell_coloring([{1}, set()])
        # Reject mismatched coloring length
        self.assertFalse(is_valid_coloring([{1}, {0}], [0]))


if __name__ == "__main__":
    unittest.main()

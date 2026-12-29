import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from chord_sim import ChordRing, bounded_load_assign, run_demo


class TestChordSimV2(unittest.TestCase):
    def test_empty_single_node_and_validation(self):
        ring = ChordRing(8)
        with self.assertRaises(ValueError): ring.successor(1)
        ring.build([10])
        self.assertEqual(ring.lookup(10, 5), (10, 0))
        with self.assertRaises(ValueError): bounded_load_assign([], ["k"])
        with self.assertRaises(ValueError): bounded_load_assign(["a"], ["k"], epsilon=-0.1)
        out = run_demo()
        self.assertLessEqual(out["avg_hops"], 6.0)
        self.assertEqual(out["bounded_load"]["overflows"], 0)


if __name__ == "__main__":
    unittest.main()

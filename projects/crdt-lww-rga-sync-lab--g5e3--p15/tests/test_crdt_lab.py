import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from crdt_lab import GCounter, PNCounter, ORSet, LWWSet, RGASequence


class TestCRDTLabV2(unittest.TestCase):
    def test_lww_set_tie_bias_and_convergence(self):
        s1, s2 = LWWSet("add"), LWWSet("add")
        s1.add("x", 5.0); s2.remove("x", 5.0); s2.add("y", 3.0)
        s1.merge(s2); s2.merge(s1)
        self.assertEqual(s1.elements(), {"x", "y"})
        self.assertEqual(s1.elements(), s2.elements())

    def test_rga_unknown_parent_no_mutation_and_convergence(self):
        r1, r2 = RGASequence("R1"), RGASequence("R2")
        with self.assertRaises(KeyError):
            r1.insert_after((99, "Z"), "!")
        self.assertEqual(r1.clock, 0)
        n1 = r1.insert_after((0, ""), "A")
        r2.insert_after((0, ""), "B")
        r1.merge(r2); r2.merge(r1)
        self.assertEqual(r1.text(), r2.text())
        r1.delete(n1); r2.merge(r1)
        self.assertNotIn("A", r2.text())


if __name__ == "__main__":
    unittest.main()

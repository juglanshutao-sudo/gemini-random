import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from crdt_lab import GCounter, PNCounter, ORSet, RGASequence


class TestCRDTLab(unittest.TestCase):
    def test_pn_counter_and_orset_convergence(self):
        c1, c2 = PNCounter("A"), PNCounter("B")
        c1.inc(5); c2.dec(2); c2.inc(1)
        c1.merge(c2); c2.merge(c1)
        self.assertEqual(c1.value(), 4)
        self.assertEqual(c1.value(), c2.value())

        s1, s2 = ORSet("A"), ORSet("B")
        s1.add("x")
        s2.merge(s1)
        s2.remove("x")  # concurrent with s1 adding "x" again
        s1.add("x")
        s1.merge(s2); s2.merge(s1)
        self.assertEqual(s1.elements(), {"x"})
        self.assertEqual(s1.elements(), s2.elements())

    def test_rga_concurrent_insert_convergence(self):
        r1, r2, r3 = RGASequence("R1"), RGASequence("R2"), RGASequence("R3")
        h = (0, "")
        n1 = r1.insert_after(h, "A")
        r2.insert_after(h, "B")
        r3.insert_after(h, "C")
        # Different merge orders
        r1.merge(r2); r1.merge(r3)
        r3.merge(r1); r3.merge(r2)
        r2.merge(r3); r2.merge(r1)
        self.assertEqual(r1.text(), r2.text())
        self.assertEqual(r2.text(), r3.text())
        r1.delete(n1)
        r2.merge(r1)
        self.assertNotIn("A", r2.text())


if __name__ == "__main__":
    unittest.main()

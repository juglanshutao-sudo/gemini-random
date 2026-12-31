import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from hrw_router import WeightedHRWRouter


class TestWeightedHRW(unittest.TestCase):
    def test_minimal_disruption_and_weights(self):
        r1 = WeightedHRWRouter({"a": 1.0, "b": 1.0, "c": 1.0, "d": 1.0})
        r2 = WeightedHRWRouter({"a": 1.0, "b": 1.0, "c": 1.0, "d": 1.0, "e": 1.0})
        moved = sum(1 for i in range(1000) if r1.route(f"k-{i}")[0] != r2.route(f"k-{i}")[0])
        self.assertLess(abs(moved / 1000.0 - 0.2), 0.05)
        rw = WeightedHRWRouter({"small": 1.0, "big": 3.0})
        big_cnt = sum(1 for i in range(2000) if rw.route(f"u-{i}")[0] == "big")
        self.assertLess(abs(big_cnt / 2000.0 - 0.75), 0.04)

    def test_validation_and_remove_node(self):
        r = WeightedHRWRouter({"a": 1.0, "b": 2.0})
        self.assertEqual(len(r.route("x", k=5)), 2)
        r.remove_node("a")
        self.assertEqual(r.route("x"), ["b"])
        with self.assertRaises(KeyError):
            r.remove_node("missing")
        with self.assertRaises(ValueError):
            r.add_node("c", -1.0)
        with self.assertRaises(ValueError):
            r.route("x", k=True)


if __name__ == "__main__":
    unittest.main()

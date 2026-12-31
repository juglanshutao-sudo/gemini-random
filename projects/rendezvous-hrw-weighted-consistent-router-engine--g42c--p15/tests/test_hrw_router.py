import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from hrw_router import WeightedHRWRouter


class TestHRWRouter(unittest.TestCase):
    def test_minimal_disruption_and_weights(self):
        r1 = WeightedHRWRouter({"n1": 1.0, "n2": 1.0, "n3": 2.0})
        keys = [f"key-{i}" for i in range(400)]
        before = {k: r1.route(k)[0] for k in keys}
        counts = {n: sum(1 for v in before.values() if v == n) for n in ("n1", "n2", "n3")}
        self.assertGreater(counts["n3"], counts["n1"])
        r1.add_node("n4", 1.0)
        moved = sum(1 for k in keys if r1.route(k)[0] != before[k])
        # Expected movement ~ 1/5 = 20%
        self.assertLess(moved / len(keys), 0.30)


if __name__ == "__main__":
    unittest.main()

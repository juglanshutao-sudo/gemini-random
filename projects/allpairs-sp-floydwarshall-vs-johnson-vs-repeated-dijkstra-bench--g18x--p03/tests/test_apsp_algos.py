import math, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from apsp_algos import floyd_warshall, johnson_apsp, repeated_dijkstra


class TestAPSPV2(unittest.TestCase):
    def test_validation_and_tiny_neg_cycle(self):
        with self.assertRaises(ValueError):
            floyd_warshall(4, [(-1, 2, 1.0)])
        with self.assertRaises(ValueError):
            repeated_dijkstra(3, [(0, 1, math.nan)])
        with self.assertRaises(ValueError):
            floyd_warshall(2, [(0, 0, -1e-13)])
        with self.assertRaises(ValueError):
            johnson_apsp(3, [(0, 1, 1.0), (1, 2, -3.0), (2, 0, 1.0)])

    def test_exact_equivalence(self):
        e = [(0, 1, 5.0), (0, 1, 2.0), (1, 2, 3.0), (2, 3, 1.0), (3, 0, 4.0)]
        a, b, c = floyd_warshall(4, e), johnson_apsp(4, e), repeated_dijkstra(4, e)
        for i in range(4):
            for j in range(4):
                self.assertAlmostEqual(a[i][j], b[i][j], places=9)
                self.assertAlmostEqual(a[i][j], c[i][j], places=9)


if __name__ == "__main__":
    unittest.main()

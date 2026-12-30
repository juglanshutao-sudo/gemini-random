import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from apsp_algos import floyd_warshall, johnson_apsp, repeated_dijkstra


class TestAPSP(unittest.TestCase):
    def test_exact_equivalence_positive_and_negative(self):
        pos_edges = [(0, 1, 2.0), (1, 2, 3.0), (0, 2, 10.0), (2, 3, 1.0), (3, 0, 4.0)]
        d_fw = floyd_warshall(4, pos_edges)
        d_jh = johnson_apsp(4, pos_edges)
        d_dj = repeated_dijkstra(4, pos_edges)
        for i in range(4):
            for j in range(4):
                self.assertAlmostEqual(d_fw[i][j], d_jh[i][j], places=9)
                self.assertAlmostEqual(d_fw[i][j], d_dj[i][j], places=9)

        neg_edges = [(0, 1, 4.0), (0, 2, 5.0), (1, 2, -2.0), (2, 3, 1.0)]
        d_fw2 = floyd_warshall(4, neg_edges)
        d_jh2 = johnson_apsp(4, neg_edges)
        for i in range(4):
            for j in range(4):
                self.assertAlmostEqual(d_fw2[i][j], d_jh2[i][j], places=9)

    def test_negative_cycle_detected(self):
        cyc = [(0, 1, 1.0), (1, 2, -3.0), (2, 0, 1.0)]
        with self.assertRaises(ValueError):
            floyd_warshall(3, cyc)
        with self.assertRaises(ValueError):
            johnson_apsp(3, cyc)


if __name__ == "__main__":
    unittest.main()

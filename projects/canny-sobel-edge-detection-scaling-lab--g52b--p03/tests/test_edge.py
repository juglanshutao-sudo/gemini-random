import unittest
from src.edge_algos import edges_roberts, edges_sobel, edges_scharr, edges_canny, edge_f1


class TestEdgeAlgos(unittest.TestCase):
    def test_step_edge_detection(self):
        img = [[0.0 if c < 10 else 1.0 for c in range(20)] for _ in range(20)]
        gt = [[1 if c == 10 and 1 <= r <= 18 else 0 for c in range(20)] for r in range(20)]
        for fn in (edges_roberts, edges_sobel, edges_scharr, edges_canny):
            pred = fn(img)
            self.assertGreater(edge_f1(pred, gt, tol_px=1), 0.75)

    def test_validation(self):
        with self.assertRaises(ValueError):
            edges_sobel([[0.0, 1.0], [1.0, 0.0]])


if __name__ == "__main__":
    unittest.main()

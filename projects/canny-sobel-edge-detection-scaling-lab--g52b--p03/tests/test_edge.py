import unittest
from src.edge_algos import edges_roberts, edges_sobel, edges_scharr, edges_canny, edge_f1


class TestEdgeAlgos(unittest.TestCase):
    def test_step_edge_detection(self):
        img = [[0.0 if c < 10 else 1.0 for c in range(20)] for _ in range(20)]
        gt = [[1 if c == 10 and 1 <= r <= 18 else 0 for c in range(20)] for r in range(20)]
        for fn in (edges_roberts, edges_sobel, edges_scharr, edges_canny):
            pred = fn(img)
            self.assertGreater(edge_f1(pred, gt, tol_px=1), 0.75)

    def test_v2_diagonal_nms_thinning_and_validation(self):
        # 45-degree diagonal step edge: NMS must thin perpendicular to edge (<= 2px on main diag)
        img = [[1.0 if (r + c) >= 10 else 0.0 for c in range(11)] for r in range(11)]
        out = edges_canny(img, low=0.10, high=0.24)
        self.assertLessEqual(sum(out[i][i] for i in range(11)), 2)
        with self.assertRaises(ValueError):
            edges_canny(img, low=0.5, high=0.1)
        with self.assertRaises(ValueError):
            edges_sobel(img, thresh=-0.1)
        with self.assertRaises(ValueError):
            edge_f1([[1, 0]], [[1, 0, 0]])


if __name__ == "__main__":
    unittest.main()

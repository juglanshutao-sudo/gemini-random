import unittest

from src.algorithms import det_bareiss_exact, det_cholesky_spd, det_lu_pivot, det_qr_householder


class TestMatrixDeterminant(unittest.TestCase):
    def test_spd_exact_agreement(self) -> None:
        m = [
            [6, 1, -1, 0],
            [1, 5, 2, 1],
            [-1, 2, 7, -1],
            [0, 1, -1, 4],
        ]
        exact = det_bareiss_exact(m)
        self.assertAlmostEqual(det_lu_pivot(m), exact, places=6)
        self.assertAlmostEqual(det_qr_householder(m), exact, places=6)
        self.assertAlmostEqual(det_cholesky_spd(m), exact, places=6)

    def test_singular_and_non_spd(self) -> None:
        sing = [[1, 2], [2, 4]]
        self.assertEqual(det_bareiss_exact(sing), 0)
        self.assertAlmostEqual(det_lu_pivot(sing), 0.0, places=9)
        self.assertAlmostEqual(det_qr_householder(sing), 0.0, places=9)
        with self.assertRaises(ValueError):
            det_cholesky_spd([[1, 2], [2, 1]])


if __name__ == "__main__":
    unittest.main()

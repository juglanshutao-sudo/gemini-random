import unittest

from src.algorithms import det_bareiss_exact, det_cholesky_spd, det_lu_pivot, det_qr_householder


class TestMatrixDet(unittest.TestCase):
    def test_spd_agreement(self) -> None:
        spd = [[4, 1, 0], [1, 3, 1], [0, 1, 2]]
        exact = det_bareiss_exact(spd)
        self.assertEqual(exact, 18)
        self.assertAlmostEqual(det_lu_pivot(spd), 18.0, places=9)
        self.assertAlmostEqual(det_qr_householder(spd), 18.0, places=9)
        self.assertAlmostEqual(det_cholesky_spd(spd), 18.0, places=9)

    def test_zero_pivot_swap_and_negative_det(self) -> None:
        mat = [[0, 1, 2], [1, 0, 3], [4, 5, 0]]
        self.assertEqual(det_bareiss_exact(mat), 22)
        self.assertAlmostEqual(det_lu_pivot(mat), 22.0, places=9)
        self.assertAlmostEqual(det_qr_householder(mat), 22.0, places=9)
        swap2 = [[0, 1], [1, 0]]
        self.assertEqual(det_bareiss_exact(swap2), -1)
        self.assertAlmostEqual(det_qr_householder(swap2), -1.0, places=9)

    def test_cholesky_rejects_nonsymmetric_and_indefinite(self) -> None:
        with self.assertRaises(ValueError):
            det_cholesky_spd([[2, 10], [1, 2]])
        with self.assertRaises(ValueError):
            det_cholesky_spd([[1, 2], [2, 1]])

    def test_bareiss_rejects_floats_and_qr_extreme_scale(self) -> None:
        with self.assertRaises(TypeError):
            det_bareiss_exact([[1.9, 0], [0, 1.9]])  # type: ignore[list-item]
        self.assertAlmostEqual(det_qr_householder([[1e100, 0], [0, 1e100]]), 1e200, delta=1e188)
        self.assertAlmostEqual(det_qr_householder([[1e-100, 0], [0, 1e-100]]), 1e-200, delta=1e-212)


if __name__ == "__main__":
    unittest.main()

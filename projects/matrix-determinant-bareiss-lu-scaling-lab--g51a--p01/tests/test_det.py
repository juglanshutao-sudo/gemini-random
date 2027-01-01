import unittest
from src.det_algos import (
    det_bareiss_exact,
    det_lu_partial_pivot,
    det_qr_householder,
    det_gaussian_no_pivot,
)


class TestDeterminantAlgos(unittest.TestCase):
    def test_exact_3x3(self):
        m = [[6, 1, 1], [4, -2, 5], [2, 8, 7]]
        # det = -306
        self.assertEqual(det_bareiss_exact(m), -306)
        self.assertAlmostEqual(det_lu_partial_pivot(m), -306.0, places=9)
        self.assertAlmostEqual(det_qr_householder(m), -306.0, places=9)
        self.assertAlmostEqual(det_gaussian_no_pivot(m), -306.0, places=9)

    def test_singular_zero(self):
        m = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        self.assertEqual(det_bareiss_exact(m), 0)
        self.assertAlmostEqual(det_lu_partial_pivot(m), 0.0, places=9)
        self.assertAlmostEqual(det_qr_householder(m), 0.0, places=9)
        self.assertAlmostEqual(det_gaussian_no_pivot(m), 0.0, places=9)

    def test_validation(self):
        with self.assertRaises(ValueError):
            det_lu_partial_pivot([])
        with self.assertRaises(TypeError):
            det_bareiss_exact([[1.5, 0], [0, 1]])
        with self.assertRaises(TypeError):
            det_lu_partial_pivot([[True, 0], [0, 1]])


if __name__ == "__main__":
    unittest.main()

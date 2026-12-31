import unittest
import numpy as np
from src.kohonen_som import KohonenSOM


class TestKohonenSOM(unittest.TestCase):
    def test_quantization_error_decreases(self):
        rng = np.random.default_rng(7)
        centers = np.array([[0.1, 0.1, 0.9], [0.9, 0.1, 0.1], [0.1, 0.9, 0.1], [0.9, 0.9, 0.1]])
        data = np.vstack([c + rng.normal(0, 0.04, size=(12, 3)) for c in centers])
        data = np.clip(data, 0.0, 1.0)
        som = KohonenSOM(8, 8, 3, lr0=0.5, seed=11)
        qe_before = som.quantization_error(data)
        som.fit(data, epochs=60, seed=11)
        qe_after = som.quantization_error(data)
        self.assertLess(qe_after, qe_before * 0.4)
        u = som.u_matrix()
        self.assertEqual(u.shape, (8, 8))
        self.assertLess(som.topographic_error(data), 0.35)


if __name__ == "__main__":
    unittest.main()

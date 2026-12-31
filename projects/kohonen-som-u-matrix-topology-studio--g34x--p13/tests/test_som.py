import unittest
import numpy as np
from src.kohonen_som import KohonenSOM


class TestKohonenSOM(unittest.TestCase):
    def test_quantization_and_small_grids(self):
        rng = np.random.default_rng(7)
        centers = np.array([[0.1, 0.1, 0.9], [0.9, 0.1, 0.1], [0.1, 0.9, 0.1], [0.9, 0.9, 0.1]])
        data = np.clip(np.vstack([c + rng.normal(0, 0.04, size=(12, 3)) for c in centers]), 0.0, 1.0)
        som = KohonenSOM(8, 8, 3, lr0=0.5, seed=11)
        qe0 = som.quantization_error(data)
        som.fit(data, epochs=60, seed=11)
        self.assertLess(som.quantization_error(data), qe0 * 0.4)
        self.assertLess(som.topographic_error(data), 0.35)
        # R5 edge-case regressions: 1x1, 1x2, and empty data
        for dims in ((1, 1), (1, 2)):
            s_small = KohonenSOM(dims[0], dims[1], 3)
            self.assertGreaterEqual(s_small.topographic_error(data), 0.0)
            self.assertEqual(s_small.quantization_error(np.empty((0, 3))), 0.0)


if __name__ == "__main__":
    unittest.main()

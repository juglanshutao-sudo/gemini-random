import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from curl_field import Perlin2D


class TestCurlField(unittest.TestCase):
    def test_curl_is_numerically_divergence_free(self):
        p = Perlin2D(seed=7)
        max_div = max(
            abs(p.divergence(0.37 * i + 0.11, 0.41 * j + 0.19))
            for i in range(5)
            for j in range(5)
        )
        self.assertLess(max_div, 1e-4)

    def test_rk4_advection_is_deterministic(self):
        p1 = Perlin2D(seed=99)
        p2 = Perlin2D(seed=99)
        r1 = p1.advect_rk4(1.2, 0.8, dt=0.05, steps=25)
        r2 = p2.advect_rk4(1.2, 0.8, dt=0.05, steps=25)
        self.assertEqual(r1, r2)
        self.assertEqual(len(r1), 26)


if __name__ == "__main__":
    unittest.main()

import unittest
from src.clifford_engine import iterate_clifford, render_density_grid, PRESETS


class TestCliffordAttractor(unittest.TestCase):
    def test_chaotic_lyapunov_positive(self):
        res = iterate_clifford(*PRESETS["silk"], steps=5000)
        self.assertGreater(res["lyapunov"], 0.0)
        self.assertEqual(res["count"], 5000)

    def test_density_grid_normalized(self):
        grid = render_density_grid(*PRESETS["ribbon"], grid_size=32, steps=4000)
        self.assertEqual(len(grid), 32)
        self.assertAlmostEqual(max(max(r) for r in grid), 1.0, places=6)

    def test_validation(self):
        with self.assertRaises(ValueError):
            iterate_clifford(float("nan"), 1.0, 1.0, 1.0, steps=100)
        with self.assertRaises(ValueError):
            iterate_clifford(1.0, 1.0, 1.0, 1.0, steps=True)


if __name__ == "__main__":
    unittest.main()

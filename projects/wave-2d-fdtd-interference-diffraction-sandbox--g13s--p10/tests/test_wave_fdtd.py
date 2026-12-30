import unittest
import numpy as np
from src.wave_fdtd import WaveFDTD2D


class TestWaveFDTD2DV2(unittest.TestCase):
    def test_cfl_guard_and_wall_bounds(self):
        with self.assertRaises(ValueError):
            WaveFDTD2D(nx=40, ny=40, c=1.0, dx=1.0, dt=0.8)
        sim = WaveFDTD2D(nx=40, ny=40)
        with self.assertRaises(ValueError):
            sim.add_double_slit(x_wall=0)

    def test_double_slit_detector_profile_and_corner_stability(self):
        sim = WaveFDTD2D(nx=50, ny=50, c=1.0, dx=1.0, dt=0.5, damping=0.0)
        sim.add_double_slit(x_wall=22, slit_sep=10, slit_width=4)
        for _ in range(300):
            u = sim.step(sources=[(8, 25, 0.12, 1.0)])
        self.assertTrue(np.all(np.isfinite(u)))
        self.assertLess(float(np.max(np.abs(u))), 2.5)
        prof = sim.get_detector_profile(42)
        self.assertEqual(len(prof), 50)
        self.assertGreater(float(np.max(prof)), 0.0)


if __name__ == "__main__":
    unittest.main()

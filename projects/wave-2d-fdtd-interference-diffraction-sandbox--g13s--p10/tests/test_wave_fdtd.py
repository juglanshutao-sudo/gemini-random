import unittest
import numpy as np
from src.wave_fdtd import WaveFDTD2D


class TestWaveFDTD2D(unittest.TestCase):
    def test_cfl_guard(self):
        with self.assertRaises(ValueError):
            WaveFDTD2D(nx=40, ny=40, c=1.0, dx=1.0, dt=0.8)

    def test_double_slit_propagation_and_stability(self):
        sim = WaveFDTD2D(nx=60, ny=60, c=1.0, dx=1.0, dt=0.5)
        sim.add_double_slit(x_wall=25, slit_sep=12, slit_width=4)
        for _ in range(80):
            u = sim.step(sources=[(10, 30, 0.12, 1.0)])
        self.assertTrue(np.all(np.isfinite(u)))
        self.assertGreater(sim.energy(), 0.0)
        self.assertTrue(np.all(u[sim.wall] == 0.0))


if __name__ == "__main__":
    unittest.main()

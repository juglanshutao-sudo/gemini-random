import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from boris_pusher import magnetic_mirror_B, simulate_boris


class TestBorisPusher(unittest.TestCase):
    def test_energy_conservation_and_mirror_reflection(self):
        zero_E = lambda x: np.zeros(3)
        B_fn = lambda x: magnetic_mirror_B(x, B0=1.0, alpha=0.4)
        xs, ke = simulate_boris([0.5, 0.0, 0.0], [0.0, 1.2, 0.4], zero_E, B_fn, dt=0.01, steps=800)
        # Boris conserves kinetic energy in pure magnetic field to machine precision
        self.assertLess(float(np.max(np.abs(ke - ke[0]))), 1e-12)
        # Particle reflects back across z-turning point
        self.assertLess(float(np.max(np.abs(xs[:, 2]))), 3.0)


if __name__ == "__main__":
    unittest.main()

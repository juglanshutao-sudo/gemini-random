import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from boris_pusher import magnetic_mirror_B, simulate_boris


class TestBorisPusherV2(unittest.TestCase):
    def test_energy_orbit_radius_and_validation(self):
        zero_E = lambda x: np.zeros(3)
        xs, ke = simulate_boris([1.0, 0.0, 0.0], [0.0, -1.0, 0.0], zero_E, lambda x: np.array([0.0, 0.0, 1.0]), dt=0.1, steps=200)
        r = np.linalg.norm(xs[:, :2], axis=1)
        self.assertLess(float(np.max(np.abs(r - 1.0))), 0.05)
        self.assertLess(float(np.max(np.abs(ke - ke[0]))), 1e-12)
        with self.assertRaises(ValueError):
            simulate_boris([0, 0, 0], [1, 0, 0], zero_E, lambda x: np.zeros(3), dt=-0.01, steps=10)


if __name__ == "__main__":
    unittest.main()

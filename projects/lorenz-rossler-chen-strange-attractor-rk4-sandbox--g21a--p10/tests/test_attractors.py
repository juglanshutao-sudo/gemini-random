import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from attractors import estimate_lyapunov, integrate_attractor


class TestAttractors(unittest.TestCase):
    def test_all_three_systems_bounded_and_chaotic(self):
        for sys_name, dt in (("lorenz", 0.01), ("rossler", 0.02), ("chen", 0.002)):
            traj = integrate_attractor(sys_name, dt=dt, steps=1000)
            self.assertTrue(np.all(np.isfinite(traj)))
            self.assertGreater(estimate_lyapunov(sys_name, dt=dt, steps=4000), 0.01)
        with self.assertRaises(ValueError):
            estimate_lyapunov("unknown")


if __name__ == "__main__":
    unittest.main()

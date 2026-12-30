import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from brusselator import hopf_threshold, turing_threshold, simulate_brusselator_2d


class TestBrusselator(unittest.TestCase):
    def test_turing_window_pattern_formation(self):
        # For a=2, du=0.1, dv=1.0: b_turing ~ 2.665 < b=4.2 < b_hopf = 5.0
        bt = turing_threshold(2.0, 0.1, 1.0)
        bh = hopf_threshold(2.0)
        self.assertLess(bt, 4.2)
        self.assertLess(4.2, bh)
        u, v = simulate_brusselator_2d(n=24, steps=500, a=2.0, b=4.2, du=0.1, dv=1.0)
        self.assertTrue(np.all(np.isfinite(u)))
        self.assertGreater(float(np.std(u)), 0.1)


if __name__ == "__main__":
    unittest.main()

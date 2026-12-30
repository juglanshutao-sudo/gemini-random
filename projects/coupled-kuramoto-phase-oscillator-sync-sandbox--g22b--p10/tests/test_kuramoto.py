import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from kuramoto import simulate_kuramoto


class TestKuramoto(unittest.TestCase):
    def test_sync_transition(self):
        _, r_low = simulate_kuramoto(n=80, K=0.2, steps=300, seed=1)
        _, r_high = simulate_kuramoto(n=80, K=4.0, steps=300, seed=1)
        self.assertGreater(float(np.mean(r_high[-50:])), 0.75)
        self.assertLess(float(np.mean(r_low[-50:])), 0.35)


if __name__ == "__main__":
    unittest.main()

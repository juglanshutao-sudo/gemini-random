import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ising2d import ONSAGER_TC, mean_field_magnetization, simulate_wolff_magnetization


class TestIsing2D(unittest.TestCase):
    def test_phase_transition_below_and_above_tc(self):
        m_low = simulate_wolff_magnetization(12, 1.5, burn=30, samples=40, seed=1)
        m_high = simulate_wolff_magnetization(12, 3.8, burn=30, samples=40, seed=2)
        self.assertGreater(m_low, 0.90)
        self.assertLess(m_high, 0.30)
        self.assertGreater(mean_field_magnetization(ONSAGER_TC), 0.7)


if __name__ == "__main__":
    unittest.main()

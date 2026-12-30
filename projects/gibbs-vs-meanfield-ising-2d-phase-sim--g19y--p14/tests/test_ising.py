import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ising2d import ONSAGER_TC, mean_field_magnetization, simulate_metropolis_magnetization, simulate_wolff_magnetization


class TestIsing2DV2(unittest.TestCase):
    def test_wolff_metropolis_agreement_and_guards(self):
        self.assertGreater(simulate_wolff_magnetization(12, 1.5, burn=30, samples=40, seed=1), 0.90)
        self.assertGreater(simulate_metropolis_magnetization(10, 1.5, burn=30, samples=40, seed=1), 0.90)
        self.assertLess(simulate_wolff_magnetization(12, 3.8, burn=30, samples=40, seed=2), 0.30)
        self.assertLess(simulate_metropolis_magnetization(10, 3.8, burn=30, samples=40, seed=2), 0.35)
        self.assertGreater(mean_field_magnetization(ONSAGER_TC), 0.7)
        with self.assertRaises(ValueError):
            mean_field_magnetization(0.0)


if __name__ == "__main__":
    unittest.main()

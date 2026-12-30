import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from billiards_sim import simulate_stadium, trajectory_divergence


class TestBilliards(unittest.TestCase):
    def test_stadium_chaotic_vs_circle_integrable(self):
        pts = simulate_stadium(0.1, 0.2, 0.73, half_len=1.0, bounces=50)
        self.assertEqual(len(pts), 51)
        div_circle = trajectory_divergence(0.0, delta=1e-6, bounces=35)
        div_stadium = trajectory_divergence(1.0, delta=1e-6, bounces=35)
        self.assertLess(div_circle, 1e-3)
        self.assertGreater(div_stadium, 0.1)


if __name__ == "__main__":
    unittest.main()

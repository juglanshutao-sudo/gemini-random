import math, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from billiards_sim import simulate_stadium, trajectory_divergence


class TestBilliards(unittest.TestCase):
    def test_stadium_chaotic_vs_circle_integrable(self):
        pts = simulate_stadium(0.1, 0.2, 0.73, half_len=1.0, bounces=50)
        self.assertEqual(len(pts), 51)
        # Unit speed preserved at every bounce
        for _, _, vx, vy in pts:
            self.assertAlmostEqual(math.hypot(vx, vy), 1.0, places=12)
        div_circle = trajectory_divergence(0.0, delta=1e-6, bounces=35)
        div_stadium = trajectory_divergence(1.0, delta=1e-6, bounces=35)
        self.assertLess(div_circle, 1e-3)
        self.assertGreater(div_stadium, 0.1)

    def test_circle_angular_momentum_and_validation(self):
        pts = simulate_stadium(0.2, 0.3, 0.85, half_len=0.0, radius=1.0, bounces=40)
        L0 = pts[0][0] * pts[0][3] - pts[0][1] * pts[0][2]
        for x, y, vx, vy in pts:
            self.assertAlmostEqual(x * vy - y * vx, L0, places=9)
        with self.assertRaises(ValueError):
            simulate_stadium(5.0, 0.0, 0.5, half_len=1.0, radius=1.0)
        with self.assertRaises(ValueError):
            simulate_stadium(0.0, 0.0, 0.5, half_len=-1.0, radius=1.0)


if __name__ == "__main__":
    unittest.main()

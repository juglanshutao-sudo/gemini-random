import unittest
from src.core import inspect_collision, minkowski_difference_hull


def square(cx: float, cy: float, half: float = 1.0):
    return [(cx - half, cy - half), (cx + half, cy - half), (cx + half, cy + half), (cx - half, cy + half)]


class TestGJKEPA(unittest.TestCase):
    def test_separated_squares_exact_distance(self):
        a = square(0.0, 0.0, 1.0)
        b = square(3.5, 0.0, 1.0)
        res = inspect_collision(a, b)
        self.assertFalse(res.colliding)
        self.assertAlmostEqual(res.distance, 1.5, places=5)

    def test_overlapping_squares_mtv_resolves_collision(self):
        a = square(0.0, 0.0, 1.0)
        b = square(1.4, 0.1, 1.0)
        res = inspect_collision(a, b)
        self.assertTrue(res.colliding)
        self.assertAlmostEqual(res.penetration_depth, 0.6, places=4)
        nx, ny = res.mtv_normal
        # Shifting A by -(depth + eps)*normal separates A and B
        eps = 1e-3
        a_sep = [(x - (res.penetration_depth + eps) * nx, y - (res.penetration_depth + eps) * ny) for x, y in a]
        res2 = inspect_collision(a_sep, b)
        self.assertFalse(res2.colliding)

    def test_minkowski_hull_nonempty(self):
        hull = minkowski_difference_hull(square(0, 0, 1), square(2, 1, 0.5))
        self.assertEqual(len(hull), 4)


if __name__ == "__main__":
    unittest.main()

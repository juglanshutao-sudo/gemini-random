import unittest
from src.core import solve_knight_tour, verify_tour


class TestKnightTour(unittest.TestCase):
    def test_open_tours(self):
        for n in (5, 6, 8, 10):
            tour = solve_knight_tour(n, (0, 0), closed=False)
            self.assertIsNotNone(tour)
            self.assertTrue(verify_tour(n, tour, closed=False))

    def test_closed_tour_even_and_odd_impossibility(self):
        tour8 = solve_knight_tour(8, (0, 0), closed=True)
        self.assertIsNotNone(tour8)
        self.assertTrue(verify_tour(8, tour8, closed=True))
        self.assertIsNone(solve_knight_tour(5, (0, 0), closed=True))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            solve_knight_tour(4)
        with self.assertRaises(ValueError):
            solve_knight_tour(8, (9, 0))


if __name__ == "__main__":
    unittest.main()


class TestKnightV2Regressions(unittest.TestCase):
    def test_open_11_and_closed_10_12(self) -> None:
        t11 = solve_knight_tour(11, (0, 0), closed=False)
        self.assertIsNotNone(t11)
        self.assertTrue(verify_tour(11, t11, closed=False))
        for n in (6, 8, 10, 12):
            tc = solve_knight_tour(n, (0, 0), closed=True)
            self.assertIsNotNone(tc, f"Closed tour failed for n={n}")
            self.assertTrue(verify_tour(n, tc, closed=True))

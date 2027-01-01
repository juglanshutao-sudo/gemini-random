import unittest
from src.rush_hour import RushHourBoard


class TestRushHour(unittest.TestCase):
    def test_bfs_optimal_solution(self):
        board = RushHourBoard([("X", 2, 1, 2, "H"), ("A", 1, 3, 3, "V"), ("B", 4, 2, 2, "H")])
        sol = board.solve_bfs()
        self.assertIsNotNone(sol)
        self.assertLessEqual(len(sol), 4)

    def test_v2_missing_red_dup_and_bool_rejected(self):
        with self.assertRaises(ValueError):
            RushHourBoard([("A", 0, 0, 2, "H")])
        with self.assertRaises(ValueError):
            RushHourBoard([("X", 2, 0, 2, "H"), ("X", 2, 3, 2, "H")])
        with self.assertRaises(ValueError):
            RushHourBoard([("X", 2, True, 2, "H")])


if __name__ == "__main__":
    unittest.main()

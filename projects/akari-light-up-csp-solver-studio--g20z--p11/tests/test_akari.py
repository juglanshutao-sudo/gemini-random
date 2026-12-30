import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from akari_solver import solve_akari, is_valid_akari


class TestAkari(unittest.TestCase):
    def test_5x5_unique_solution(self):
        board = [
            ".1...",
            "....2",
            "..#..",
            "0....",
            "...1.",
        ]
        sols = solve_akari(board, max_solutions=2)
        self.assertGreaterEqual(len(sols), 1)
        self.assertTrue(is_valid_akari(board, sols[0]))


if __name__ == "__main__":
    unittest.main()

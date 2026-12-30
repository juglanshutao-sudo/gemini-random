import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from skyscrapers_csp import solve_skyscrapers


class TestSkyscrapers(unittest.TestCase):
    def test_unique_4x4_solution(self):
        sols = solve_skyscrapers(4, [3, 2, 1, 2], [2, 2, 3, 1], [2, 2, 1, 3], [2, 2, 3, 1], limit=2)
        self.assertEqual(len(sols), 1)
        self.assertEqual(sols[0], [[2, 1, 4, 3], [3, 4, 1, 2], [4, 2, 3, 1], [1, 3, 2, 4]])


if __name__ == "__main__":
    unittest.main()

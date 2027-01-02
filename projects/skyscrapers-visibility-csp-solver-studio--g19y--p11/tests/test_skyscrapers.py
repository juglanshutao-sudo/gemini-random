import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from skyscrapers_csp import solve_skyscrapers


class TestSkyscrapersV2(unittest.TestCase):
    def test_unique_solution_wildcards_and_validation(self):
        sols = solve_skyscrapers(4, [3, 2, 1, 2], [2, 2, 3, 1], [2, 2, 1, 3], [2, 2, 3, 1], limit=2)
        self.assertEqual(len(sols), 1)
        self.assertEqual(sols[0], [[2, 1, 4, 3], [3, 4, 1, 2], [4, 2, 3, 1], [1, 3, 2, 4]])
        # Wildcard 0 clues yield multiple solutions up to limit
        self.assertEqual(len(solve_skyscrapers(3, [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0], limit=3)), 3)
        with self.assertRaises(ValueError):
            solve_skyscrapers(2, [-1, 0], [0, 0], [0, 0], [0, 0])


if __name__ == "__main__":
    unittest.main()

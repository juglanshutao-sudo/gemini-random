import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from akari_solver import solve_akari, is_valid_akari


class TestAkari(unittest.TestCase):
    def test_unique_solution_unsat_and_validation(self):
        # 5x5 Akari puzzle with a provably unique solution
        unique_board = [
            "1....",
            "..2..",
            ".1#1.",
            "..2..",
            "....1",
        ]
        sols = solve_akari(unique_board, max_solutions=2)
        self.assertEqual(len(sols), 1)
        self.assertTrue(is_valid_akari(unique_board, sols[0]))
        # Out-of-bounds bulb must be rejected cleanly
        self.assertFalse(is_valid_akari(unique_board, {(99, 99)}))
        # Unsatisfiable board (wall '4' at corner has only 2 neighbors)
        self.assertEqual(solve_akari(["4.", ".."], max_solutions=2), [])
        with self.assertRaises(ValueError):
            solve_akari(["..", "."])


if __name__ == "__main__":
    unittest.main()

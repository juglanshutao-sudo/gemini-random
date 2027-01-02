import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from fillomino import solve_fillomino, validate_fillomino

class TestFillomino(unittest.TestCase):
    def test_solve_4x4(self):
        clues = [[3,0,2,0],[0,1,0,4],[5,0,4,0],[0,5,0,1]]
        sol = solve_fillomino(clues, max_val=5)
        self.assertIsNotNone(sol)
        self.assertTrue(validate_fillomino(sol))

    def test_validation_and_unsolvable_pruning(self):
        self.assertFalse(validate_fillomino([]))
        self.assertFalse(validate_fillomino([[True, 1], [1, 1]]))
        self.assertFalse(validate_fillomino([[1, 2], [1]]))
        with self.assertRaises(ValueError):
            solve_fillomino([[1, 0], [0]])
        # Unsolvable: a 6 trapped in a 2x2 grid
        self.assertIsNone(solve_fillomino([[6, 0], [0, 0]], max_val=6))

if __name__ == "__main__":
    unittest.main()

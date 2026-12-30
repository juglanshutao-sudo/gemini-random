import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from takuzu import solve_takuzu, validate_takuzu

class TestTakuzu(unittest.TestCase):
    def test_solve_6x6(self):
        clues = [[1,-1,-1,0,-1,-1],[-1,-1,1,-1,-1,0],[-1,0,-1,-1,1,-1],[0,-1,-1,1,-1,-1],[-1,-1,0,-1,-1,1],[-1,1,-1,-1,0,-1]]
        sol = solve_takuzu(clues)
        self.assertIsNotNone(sol)
        self.assertTrue(validate_takuzu(sol))

if __name__ == "__main__":
    unittest.main()

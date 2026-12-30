import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from heyawake import solve_heyawake, is_valid_heyawake_solution

class TestHeyawake(unittest.TestCase):
    def test_4x4_heyawake_solver_and_rejects_incomplete_grid(self):
        rooms = [
            {"cells": [(0,0),(0,1),(1,0),(1,1)], "clue": 1},
            {"cells": [(0,2),(0,3),(1,2),(1,3)], "clue": 1},
            {"cells": [(2,0),(2,1),(3,0),(3,1)], "clue": 1},
            {"cells": [(2,2),(2,3),(3,2),(3,3)], "clue": 2},
        ]
        ok_inc, _ = is_valid_heyawake_solution(4, 4, rooms, [[-1]*4 for _ in range(4)])
        self.assertFalse(ok_inc)
        sols = solve_heyawake(4, 4, rooms, limit=5)
        self.assertGreaterEqual(len(sols), 1)
        for s in sols:
            ok, msg = is_valid_heyawake_solution(4, 4, rooms, s)
            self.assertTrue(ok, msg)

if __name__ == "__main__":
    unittest.main()

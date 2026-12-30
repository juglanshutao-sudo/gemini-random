import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tents_csp import solve_tents, validate_solution, has_perfect_tree_matching

class TestTentsCSP(unittest.TestCase):
    def test_5x5_solvable_and_valid(self):
        n = 5
        trees = [(0, 1), (1, 4), (2, 0), (3, 2), (4, 4)]
        # Ground truth tents: (0,0), (0,4), (2,1), (3,3), (4,3) -> wait (3,3) touches (4,3)!
        # Let's use valid non-touching tents: (0,0), (0,4), (2,1), (3,3), (4,4)->tree.
        # Valid non-touching tents for trees [(0,1),(1,4),(2,0),(3,2),(4,4)]:
        # (0,0) for (0,1); (0,4) for (1,4); (2,1) for (2,0) [no, touches nothing!];
        # (3,3) for (3,2) [wait (2,1) and (3,3) don't touch!]; (4,4) -> (4,3) touches (3,3).
        # Use (2,0)->(3,0), (3,2)->(2,2), (4,4)->(4,3): check king dist:
        # (0,0), (0,4), (2,2), (3,0), (4,3) -> pairwise max(|dr|,|dc|) >= 2!
        tents_gt = {(0, 0), (0, 4), (2, 2), (3, 0), (4, 3)}
        row_clues = [sum(1 for r, _ in tents_gt if r == i) for i in range(n)]
        col_clues = [sum(1 for _, c in tents_gt if c == j) for j in range(n)]
        ok, msg = validate_solution(n, trees, row_clues, col_clues, tents_gt)
        self.assertTrue(ok, msg)
        sols, stats = solve_tents(n, trees, row_clues, col_clues, max_solutions=2)
        self.assertGreaterEqual(len(sols), 1)
        self.assertGreater(stats["nodes"], 0)
        for s in sols:
            ok, msg = validate_solution(n, trees, row_clues, col_clues, s)
            self.assertTrue(ok, msg)

    def test_reject_diagonal_touching(self):
        n = 4
        trees = [(0, 1), (2, 1)]
        tents = {(0, 0), (1, 1)}  # diagonally adjacent!
        ok, _ = validate_solution(n, trees, [1, 1, 0, 0], [1, 1, 0, 0], tents)
        self.assertFalse(ok)

    def test_bipartite_matching_required(self):
        # Two trees share only one orthogonal tent candidate -> no perfect matching
        self.assertFalse(has_perfect_tree_matching([(0, 0), (0, 2)], {(0, 1), (3, 3)}, 4))

if __name__ == "__main__":
    unittest.main()

import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from lits_solver import solve_lits, SAMPLE_GRID_6X6, is_connected, has_2x2_block


class TestLITSSolver(unittest.TestCase):
    def test_sample_6x6_solution_valid(self):
        sol = solve_lits(SAMPLE_GRID_6X6)
        self.assertIsNotNone(sol)
        self.assertEqual(len(sol), 6)
        all_cells = {c for _, cells in sol.values() for c in cells}
        self.assertEqual(len(all_cells), 24)
        self.assertTrue(is_connected(all_cells))
        self.assertFalse(has_2x2_block(all_cells))
        # No touching regions with same shape
        cell_shape = {c: sh for sh, cells in sol.values() for c in cells}
        for (r, c), sh in cell_shape.items():
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nb = (r + dr, c + dc)
                if nb in cell_shape and SAMPLE_GRID_6X6[nb[0]][nb[1]] != SAMPLE_GRID_6X6[r][c]:
                    self.assertNotEqual(sh, cell_shape[nb])


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from tapa_csp import cyclic_runs, partial_clue_ok, solve_tapa


class TestTapaCSP(unittest.TestCase):
    def test_cyclic_runs_and_pruning(self):
        self.assertEqual(cyclic_runs([1, 1, 0, 1, 0, 0, 0, 1]), (1, 3))
        self.assertEqual(cyclic_runs([0]*8), (0,))
        self.assertFalse(partial_clue_ok([1, 1, 1, -1, 0, 0, 0, 0], (1, 2)))  # run of 3 > max(1,2)

    def test_solve_and_invalid_clue_rejected(self):
        sols = solve_tapa(4, 4, {(1, 1): (4,), (2, 2): (2,)}, max_solutions=1)
        self.assertGreaterEqual(len(sols), 1)
        with self.assertRaises(ValueError):
            solve_tapa(4, 4, {(1, 1): (9,)})
        with self.assertRaises(ValueError):
            solve_tapa(4, 4, {(1, 1): (0, 2)})


if __name__ == "__main__":
    unittest.main()

import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from tapa_csp import solve_tapa, ring_run_lengths, has_2x2_black, black_is_connected


class TestTapa(unittest.TestCase):
    def test_cyclic_ring_runs(self):
        # Wrap-around run of length 3 + separate run of length 1
        self.assertEqual(ring_run_lengths([1, 1, 0, 1, 0, 0, 0, 1]), (1, 3))
        self.assertEqual(ring_run_lengths([0] * 8), (0,))
        self.assertEqual(ring_run_lengths([1] * 8), (8,))

    def test_solve_4x4_tapa(self):
        clues = {(1, 1): (4,), (2, 2): (2,)}
        sols = solve_tapa(4, 4, clues, max_solutions=1)
        self.assertEqual(len(sols), 1)
        self.assertFalse(has_2x2_black(sols[0]))
        self.assertTrue(black_is_connected(sols[0]))

    def test_out_of_bounds_raises(self):
        with self.assertRaises(ValueError):
            solve_tapa(4, 4, {(5, 0): (2,)})


if __name__ == "__main__":
    unittest.main()

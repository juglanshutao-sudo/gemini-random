import unittest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from masyu_csp import solve_masyu, validate_masyu, PRESETS

class TestMasyuV2(unittest.TestCase):
    def test_preset_solves_and_validates(self):
        n, pearls = PRESETS["4x4_intro"]
        sols = solve_masyu(n, pearls)
        self.assertGreaterEqual(len(sols), 1)
        ok, _ = validate_masyu(n, pearls, sols[0])
        self.assertTrue(ok)

    def test_rejects_out_of_bounds_and_invalid_pearl_type(self):
        bad_edges = {((0, 2), (1, 2)), ((1, 2), (1, 3)), ((1, 3), (0, 3)), ((0, 3), (0, 2))}
        ok, _ = validate_masyu(2, {}, bad_edges)
        self.assertFalse(ok)
        ok2, _ = validate_masyu(4, {(0, 0): "X"}, set())
        self.assertFalse(ok2)

    def test_unsolvable_board(self):
        # Black pearl at (0,0) and (0,1) on 3x3 cannot both have straight-2 arms
        sols = solve_masyu(3, {(0, 0): "B", (0, 1): "B", (0, 2): "B"})
        self.assertEqual(len(sols), 0)

if __name__ == "__main__":
    unittest.main()

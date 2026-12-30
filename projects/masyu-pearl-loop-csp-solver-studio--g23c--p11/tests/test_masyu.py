import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from masyu_csp import solve_masyu, validate_masyu, PRESETS

class TestMasyu(unittest.TestCase):
    def test_preset_solvable_and_valid(self):
        cfg = PRESETS["4x4_intro"]
        sols = solve_masyu(cfg["n"], cfg["pearls"], max_solutions=2)
        self.assertGreaterEqual(len(sols), 1)
        ok, msg = validate_masyu(cfg["n"], cfg["pearls"], sols[0])
        self.assertTrue(ok, msg)

if __name__ == "__main__":
    unittest.main()

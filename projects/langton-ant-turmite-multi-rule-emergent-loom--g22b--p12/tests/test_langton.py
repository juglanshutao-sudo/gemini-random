import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from langton_turmite import simulate_langton, simulate_turmite

class TestLangtonTurmiteV2(unittest.TestCase):
    def test_classic_rl_highway_and_turmite(self):
        out = simulate_langton("RL", steps=12000)
        self.assertGreater(out["nonzero_cells"], 600)
        # Classic Langton expressed as 1-state Turmite
        tbl = {(0, 0): (1, 1, 0), (0, 1): (0, -1, 0)}
        t_out = simulate_turmite(tbl, steps=12000)
        self.assertEqual(t_out["nonzero_cells"], out["nonzero_cells"])
        with self.assertRaises(ValueError):
            simulate_langton("RL", steps=-1)

if __name__ == "__main__":
    unittest.main()

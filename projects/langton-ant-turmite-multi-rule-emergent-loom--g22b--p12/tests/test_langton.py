import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from langton_turmite import simulate_langton


class TestLangton(unittest.TestCase):
    def test_classic_rl_highway_growth(self):
        out = simulate_langton("RL", steps=11000)
        self.assertGreater(out["visited_cells"], 600)
        x0, x1, y0, y1 = out["bbox"]
        self.assertGreater(max(x1 - x0, y1 - y0), 40)


if __name__ == "__main__":
    unittest.main()

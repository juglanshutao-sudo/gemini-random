import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from dots_boxes_engine import DotsAndBoxes


class TestDotsAndBoxes(unittest.TestCase):
    def test_box_completion_and_r5_bounds_and_depth_guards(self):
        g = DotsAndBoxes(2, 2)
        with self.assertRaises(ValueError):
            g.apply(("h", -1, 0))
        with self.assertRaises(ValueError):
            g.apply(("v", 0, -1))
        with self.assertRaises(ValueError):
            g.best_move(depth=0)
        self.assertEqual(g.apply(("h", 0, 0)), 0)
        self.assertEqual(g.apply(("h", 1, 0)), 0)
        self.assertEqual(g.apply(("v", 0, 0)), 0)
        self.assertEqual(g.apply(("v", 0, 1)), 1)
        self.assertEqual(g.turn, -1)

    def test_ai_captures_ready_box(self):
        g = DotsAndBoxes(2, 2)
        g.h[0][0] = g.h[1][0] = g.v[0][0] = True
        g.turn = -1
        self.assertEqual(g.best_move(depth=2), ("v", 0, 1))


if __name__ == "__main__":
    unittest.main()

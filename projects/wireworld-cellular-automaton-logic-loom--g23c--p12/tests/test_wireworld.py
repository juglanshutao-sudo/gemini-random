import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from wireworld import make_clock_loop, step_wireworld, HEAD
class TestWireworld(unittest.TestCase):
    def test_clock_period_and_head_conservation(self):
        g0 = make_clock_loop()
        g = g0
        for _ in range(8):
            g = step_wireworld(g)
            self.assertEqual(sum(v == HEAD for row in g for v in row), 1)
        self.assertEqual(g, g0)
if __name__ == "__main__": unittest.main()

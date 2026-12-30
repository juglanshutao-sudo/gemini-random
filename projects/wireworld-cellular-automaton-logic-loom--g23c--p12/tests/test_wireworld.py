import unittest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from wireworld import step_wireworld, make_clock_loop, make_diode, make_or_gate, HEAD

class TestWireworldV2(unittest.TestCase):
    def test_clock_period_8(self):
        g0 = make_clock_loop()
        g = g0
        for _ in range(8):
            g = step_wireworld(g)
        self.assertEqual(g, g0)

    def test_diode_forward_passes_and_reverse_blocks(self):
        gf = make_diode(forward=True)
        reached_right = False
        for _ in range(12):
            gf = step_wireworld(gf)
            if gf[1][8] == HEAD:
                reached_right = True
        self.assertTrue(reached_right)

        gr = make_diode(forward=False)
        reached_left = False
        for _ in range(12):
            gr = step_wireworld(gr)
            if gr[1][0] == HEAD:
                reached_left = True
        self.assertFalse(reached_left)

    def test_or_gate_truth_table_and_validation(self):
        for a in (False, True):
            for b in (False, True):
                g = make_or_gate(a, b)
                fired = False
                for _ in range(10):
                    g = step_wireworld(g)
                    if g[2][7] == HEAD:
                        fired = True
                self.assertEqual(fired, a or b)
        with self.assertRaises(ValueError):
            step_wireworld([])

if __name__ == "__main__":
    unittest.main()

import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dlog_algos import dlog_brute, dlog_bsgs, dlog_pohlig_hellman, dlog_pollard_rho, factor_int


class TestDiscreteLog(unittest.TestCase):
    def test_prime_order_subgroup(self):
        p, q, g = 2039, 1019, 4
        for x in (0, 1, 42, 517, 1018):
            h = pow(g, x, p)
            self.assertEqual(dlog_brute(g, h, p, q), x)
            self.assertEqual(dlog_bsgs(g, h, p, q), x)
            self.assertEqual(dlog_pollard_rho(g, h, p, q), x)
            self.assertEqual(dlog_pohlig_hellman(g, h, p, q), x)

    def test_non_primitive_root_order_multiple(self):
        # R1 regression: ord_1009(2) = 504, caller passes order = 1008
        self.assertEqual(dlog_pohlig_hellman(2, 9, 1009, 1008), 114)
        self.assertEqual(dlog_bsgs(2, 9, 1009, 1008), 114)

    def test_smooth_order_and_validation(self):
        p, order, g = 257, 256, 3
        for x in (0, 19, 128, 255):
            h = pow(g, x, p)
            self.assertEqual(dlog_pohlig_hellman(g, h, p, order), x)
        with self.assertRaises(ValueError):
            dlog_bsgs(2, 1, 11, 0)
        with self.assertRaises(ValueError):
            dlog_pollard_rho(0, 1, 11, 10)
        with self.assertRaises(ValueError):
            factor_int(0)


if __name__ == "__main__":
    unittest.main()

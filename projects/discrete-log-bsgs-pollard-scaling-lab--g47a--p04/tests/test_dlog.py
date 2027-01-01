import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dlog_algos import dlog_brute, dlog_bsgs, dlog_pohlig_hellman, dlog_pollard_rho


class TestDiscreteLog(unittest.TestCase):
    def test_prime_order_subgroup(self):
        # p = 2000003 (safe prime, q = 1000001? no, check small safe prime p=2039, q=1019)
        p, q, g = 2039, 1019, 4  # 2^2 = 4 has order 1019
        for x in (0, 1, 42, 517, 1018):
            h = pow(g, x, p)
            self.assertEqual(dlog_brute(g, h, p, q), x)
            self.assertEqual(dlog_bsgs(g, h, p, q), x)
            self.assertEqual(dlog_pollard_rho(g, h, p, q), x)
            self.assertEqual(dlog_pohlig_hellman(g, h, p, q), x)

    def test_smooth_order_pohlig_hellman(self):
        # p = 257 (p-1 = 2^8 = 256), g = 3 is primitive root
        p, order, g = 257, 256, 3
        for x in (0, 19, 128, 255):
            h = pow(g, x, p)
            self.assertEqual(dlog_bsgs(g, h, p, order), x)
            self.assertEqual(dlog_pohlig_hellman(g, h, p, order), x)
            self.assertEqual(dlog_pollard_rho(g, h, p, order), x)

    def test_unsolvable_returns_none(self):
        # g=4 has order 1019 in Z_2039*; -1 = 2038 is not a quadratic residue
        self.assertIsNone(dlog_bsgs(4, 2038, 2039, 1019))
        self.assertIsNone(dlog_brute(4, 2038, 2039, 1019))


if __name__ == "__main__":
    unittest.main()

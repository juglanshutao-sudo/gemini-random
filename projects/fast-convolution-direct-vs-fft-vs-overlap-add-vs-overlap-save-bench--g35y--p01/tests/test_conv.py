import unittest
import numpy as np
from src.conv_engines import ENGINES, conv_direct


class TestFastConvolution(unittest.TestCase):
    def test_exact_equivalence(self):
        rng = np.random.default_rng(42)
        for slen, klen in ((17, 5), (256, 33), (1024, 129)):
            x = rng.standard_normal(slen)
            h = rng.standard_normal(klen)
            ref = conv_direct(x, h)
            for name, fn in ENGINES.items():
                got = fn(x, h)
                self.assertEqual(got.shape, ref.shape, name)
                self.assertLess(float(np.max(np.abs(got - ref))), 1e-10, name)

    def test_invalid_inputs(self):
        for fn in ENGINES.values():
            with self.assertRaises(ValueError):
                fn(np.array([]), np.array([1.0]))


if __name__ == "__main__":
    unittest.main()

import unittest
import numpy as np
from src.conv_engines import ENGINES, conv_direct, conv_overlap_add, conv_overlap_save


class TestFastConvolution(unittest.TestCase):
    def test_exact_equivalence_and_edge_shapes(self):
        rng = np.random.default_rng(42)
        for slen, klen in ((1, 1), (5, 100), (17, 5), (256, 33), (1024, 129)):
            x = rng.standard_normal(slen)
            h = rng.standard_normal(klen)
            ref = conv_direct(x, h)
            for name, fn in ENGINES.items():
                got = fn(x, h)
                self.assertEqual(got.shape, ref.shape, name)
                self.assertLess(float(np.max(np.abs(got - ref))), 1e-10, name)
        # Explicit small block_size=1
        x, h = rng.standard_normal(12), rng.standard_normal(5)
        ref = conv_direct(x, h)
        self.assertLess(float(np.max(np.abs(conv_overlap_add(x, h, 1) - ref))), 1e-11)
        self.assertLess(float(np.max(np.abs(conv_overlap_save(x, h, 1) - ref))), 1e-11)

    def test_invalid_inputs(self):
        for fn in ENGINES.values():
            with self.assertRaises(ValueError):
                fn(np.array([]), np.array([1.0]))
        with self.assertRaises(ValueError):
            conv_overlap_add(np.ones(5), np.ones(3), block_size=0)
        with self.assertRaises(ValueError):
            conv_overlap_save(np.ones(5), np.ones(3), block_size=-2)


if __name__ == "__main__":
    unittest.main()

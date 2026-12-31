import unittest
import numpy as np
from src.dct_engines import SOLVERS, make_piecewise_signal, idct2_ortho, compaction_psnr


class TestDCTEngines(unittest.TestCase):
    def test_agreement_and_roundtrip_pow2_and_odd(self):
        for n in (16, 65, 128):
            x = make_piecewise_signal(n, seed=7)
            ref = SOLVERS["SciPy PocketFFT"](x)
            for name, fn in SOLVERS.items():
                c = fn(x)
                self.assertLess(float(np.linalg.norm(c - ref) / np.linalg.norm(ref)), 1e-11, name)
                rec = idct2_ortho(c)
                self.assertLess(float(np.linalg.norm(rec - x) / np.linalg.norm(x)), 1e-11, name)

    def test_compaction_and_validation(self):
        x = make_piecewise_signal(256, seed=3)
        c = SOLVERS["Lee (1984) Radix-2"](x)
        self.assertGreater(compaction_psnr(x, c, 0.15), 20.0)
        with self.assertRaises(ValueError):
            compaction_psnr(x, c[:-1], 0.15)
        with self.assertRaises(ValueError):
            SOLVERS["Makhoul N-FFT"](np.array([1.0]))

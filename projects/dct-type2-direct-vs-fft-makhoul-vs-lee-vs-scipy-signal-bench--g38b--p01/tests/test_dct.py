import unittest
import numpy as np
from src.dct_engines import SOLVERS, make_piecewise_signal, idct2_ortho, compaction_psnr


class TestDCTEngines(unittest.TestCase):
    def test_agreement_and_roundtrip(self):
        for n in (32, 65, 128):
            x = make_piecewise_signal(n, seed=7)
            ref = SOLVERS["SciPy PocketFFT"](x)
            for name, fn in SOLVERS.items():
                c = fn(x)
                self.assertLess(float(np.linalg.norm(c - ref) / np.linalg.norm(ref)), 1e-12, name)
                rec = idct2_ortho(c)
                self.assertLess(float(np.linalg.norm(rec - x) / np.linalg.norm(x)), 1e-12, name)

    def test_compaction_and_validation(self):
        x = make_piecewise_signal(256, seed=3)
        c = SOLVERS["Makhoul N-FFT"](x)
        self.assertGreater(compaction_psnr(x, c, 0.15), 20.0)
        with self.assertRaises(ValueError):
            SOLVERS["Makhoul N-FFT"](np.array([1.0]))
        with self.assertRaises(ValueError):
            SOLVERS["Makhoul N-FFT"](np.array([1.0, np.nan, 2.0]))

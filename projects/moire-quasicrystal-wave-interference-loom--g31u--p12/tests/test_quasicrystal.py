import math, sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from quasicrystal import quasicrystal_field, moire_bilayer_field, moire_superlattice_period


class TestQuasicrystal(unittest.TestCase):
    def test_bounds_and_symmetry(self):
        f = quasicrystal_field(64, symmetry=5, freq=5.0)
        self.assertEqual(f.shape, (64, 64))
        self.assertLessEqual(float(np.max(np.abs(f))), 1.0 + 1e-9)

    def test_moire_period_formula(self):
        # At 60 degrees, 2*sin(30 deg) = 1 => L == a
        self.assertAlmostEqual(moire_superlattice_period(1.0, 60.0), 1.0, places=9)
        self.assertTrue(math.isinf(moire_superlattice_period(1.0, 0.0)))

    def test_bilayer_field(self):
        f = moire_bilayer_field(48, twist_deg=3.5, freq=8.0)
        self.assertEqual(f.shape, (48, 48))
        self.assertLessEqual(float(np.max(np.abs(f))), 1.0 + 1e-9)


if __name__ == "__main__":
    unittest.main()

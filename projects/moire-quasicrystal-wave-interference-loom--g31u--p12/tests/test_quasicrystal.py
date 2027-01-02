import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from quasicrystal import moire_bilayer_field, quasicrystal_field


class TestQuasicrystal(unittest.TestCase):
    def test_field_bounds_and_validation(self):
        q = quasicrystal_field(64, symmetry=5, freq=5.0)
        self.assertEqual(q.shape, (64, 64))
        self.assertLessEqual(float(q.max()), 1.0 + 1e-9)
        self.assertGreaterEqual(float(q.min()), -1.0 - 1e-9)
        m = moire_bilayer_field(64, twist_deg=5.0, symmetry=3, phase=0.5)
        self.assertEqual(m.shape, (64, 64))
        with self.assertRaises(ValueError):
            moire_bilayer_field(4, twist_deg=5.0)


if __name__ == "__main__":
    unittest.main()

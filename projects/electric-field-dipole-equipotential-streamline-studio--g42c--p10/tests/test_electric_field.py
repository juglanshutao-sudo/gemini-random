import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from electric_field import potential_and_field, trace_streamline


class TestElectricField(unittest.TestCase):
    def test_dipole_symmetry_and_streamline(self):
        dipole = [(-1.0, 0.0, 1.0), (1.0, 0.0, -1.0)]
        v, ex, ey = potential_and_field(0.0, 0.0, dipole)
        self.assertAlmostEqual(v, 0.0, places=6)
        self.assertGreater(ex, 0.0)
        self.assertAlmostEqual(ey, 0.0, places=6)
        pts = trace_streamline(-0.85, 0.05, dipole)
        self.assertGreater(len(pts), 10)


if __name__ == "__main__":
    unittest.main()

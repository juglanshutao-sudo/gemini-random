import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from electric_field import electric_field, electric_potential, trace_streamline


class TestElectricField(unittest.TestCase):
    def test_dipole_symmetry_and_streamline(self):
        dipole = [(-1.0, 0.0, 1.0), (1.0, 0.0, -1.0)]
        self.assertAlmostEqual(electric_potential(dipole, 0.0, 0.0), 0.0, places=9)
        ex, ey = electric_field(dipole, 0.0, 0.0)
        self.assertGreater(ex, 0.0)
        self.assertAlmostEqual(ey, 0.0, places=9)
        pts = trace_streamline(dipole, -0.8, 0.1, step=0.05, max_steps=60)
        self.assertGreater(len(pts), 5)

    def test_validation_guards(self):
        dipole = [(-1.0, 0.0, 1.0)]
        with self.assertRaises(ValueError):
            electric_potential(dipole, -1.0, 0.0, eps=0.0)
        with self.assertRaises(ValueError):
            trace_streamline(dipole, 0.0, 0.0, step=0.0)


if __name__ == "__main__":
    unittest.main()

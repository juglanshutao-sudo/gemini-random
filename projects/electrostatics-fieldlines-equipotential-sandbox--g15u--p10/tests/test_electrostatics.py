import math
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from electrostatics_sim import Charge, electric_field, electric_potential, gauss_circle_flux, trace_field_line_rk4


class TestElectrostatics(unittest.TestCase):
    def test_gauss_law_enclosed_and_external(self):
        charges = [Charge(0.2, -0.1, 2.0), Charge(-0.4, 0.3, -0.5), Charge(3.5, 0.0, 5.0)]
        flux, theory = gauss_circle_flux(charges, 0.0, 0.0, radius=1.5, n_samples=720)
        self.assertAlmostEqual(flux, theory, places=2)
        self.assertAlmostEqual(theory, 2.0 * math.pi * 1.5, places=6)

    def test_field_matches_negative_gradient_of_potential(self):
        charges = [Charge(-1.0, 0.0, 1.5), Charge(1.0, 0.5, -1.0)]
        x, y, h = 0.2, -0.4, 1e-5
        ex, ey = electric_field(charges, x, y)
        gx = -(electric_potential(charges, x + h, y) - electric_potential(charges, x - h, y)) / (2 * h)
        gy = -(electric_potential(charges, x, y + h) - electric_potential(charges, x, y - h)) / (2 * h)
        self.assertAlmostEqual(ex, gx, places=5)
        self.assertAlmostEqual(ey, gy, places=5)

    def test_dipole_field_line_connects_charges(self):
        charges = [Charge(-1.0, 0.0, 1.0), Charge(1.0, 0.0, -1.0)]
        pts = trace_field_line_rk4(charges, -0.8, 0.15, direction=1.0, step=0.04, max_steps=200)
        end_x, end_y = pts[-1]
        self.assertLess(math.hypot(end_x - 1.0, end_y - 0.0), 0.2)


if __name__ == "__main__":
    unittest.main()

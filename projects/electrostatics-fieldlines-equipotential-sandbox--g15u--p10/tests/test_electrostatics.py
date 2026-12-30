import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from electrostatics_sim import Charge, electric_field, trace_field_line_rk4, gauss_circle_flux


class TestElectrostatics(unittest.TestCase):
    def test_gauss_law_enclosed_external_and_boundary(self):
        charges = [Charge(0.0, 0.0, 2.0), Charge(3.0, 0.0, -5.0)]
        flux, theory = gauss_circle_flux(charges, 0.0, 0.0, radius=1.2, n_samples=720)
        self.assertAlmostEqual(flux, theory, delta=0.02)
        flux_b, theory_b = gauss_circle_flux([Charge(1.0, 0.0, 1.0)], 0.0, 0.0, radius=1.0, n_samples=720)
        self.assertAlmostEqual(flux_b, theory_b, delta=0.05)

    def test_null_saddle_terminates_without_oscillation(self):
        charges = [Charge(-1.0, 0.0, 1.0), Charge(1.0, 0.0, 1.0)]
        pts = trace_field_line_rk4(charges, -0.5, 0.0, direction=1.0, step=0.05, max_steps=100)
        self.assertLess(len(pts), 40)

    def test_dipole_field_line_reaches_negative_charge(self):
        charges = [Charge(-1.0, 0.0, 1.0), Charge(1.0, 0.0, -1.0)]
        pts = trace_field_line_rk4(charges, -0.82, 0.15, direction=1.0, step=0.04, max_steps=200)
        self.assertGreater(len(pts), 15)
        self.assertGreater(pts[-1][0], 0.5)


if __name__ == "__main__":
    unittest.main()

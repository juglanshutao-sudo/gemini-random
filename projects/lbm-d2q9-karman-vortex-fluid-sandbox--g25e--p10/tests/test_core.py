import unittest
import numpy as np
from src.core import CX, CY, D2Q9Solver, LBMConfig, OPP, W


class TestD2Q9Solver(unittest.TestCase):
    def test_lattice_weights_and_symmetry(self):
        self.assertAlmostEqual(float(np.sum(W)), 1.0, places=12)
        self.assertAlmostEqual(float(np.sum(W * CX)), 0.0, places=12)
        self.assertAlmostEqual(float(np.sum(W * CY)), 0.0, places=12)
        for i in range(9):
            self.assertEqual(CX[i], -CX[OPP[i]])
            self.assertEqual(CY[i], -CY[OPP[i]])

    def test_periodic_mass_conservation(self):
        cfg = LBMConfig(nx=32, ny=16, u0=0.05, reynolds=80.0, periodic_only=True)
        solver = D2Q9Solver(cfg)
        initial_mass = float(np.sum(solver.rho))
        stats = solver.run(40)
        self.assertAlmostEqual(stats[-1]["total_mass"], initial_mass, places=8)

    def test_cylinder_wake_vorticity_and_stability(self):
        cfg = LBMConfig(nx=80, ny=32, u0=0.08, reynolds=100.0, cyl_x=20.0, cyl_y=16.0, cyl_r=4.0)
        solver = D2Q9Solver(cfg)
        stats = solver.run(60)
        self.assertTrue(np.all(np.isfinite(solver.f)))
        self.assertGreater(stats[-1]["max_vorticity"], 1e-3)
        self.assertTrue(np.all(solver.ux[solver.obstacle] == 0.0))
        self.assertTrue(np.all(solver.uy[solver.obstacle] == 0.0))


if __name__ == "__main__":
    unittest.main()

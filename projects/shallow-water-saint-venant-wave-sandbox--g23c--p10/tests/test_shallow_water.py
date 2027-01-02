import unittest, sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from shallow_water import simulate_shallow_water

class TestShallowWaterV2(unittest.TestCase):
    def test_mass_conservation_and_auto_substepping_prevents_nan(self):
        out = simulate_shallow_water(nx=16, ny=16, steps=40, dt=0.3)
        self.assertFalse(math.isnan(out["mass_final"]))
        self.assertGreater(out["substeps_total"], 40)
        self.assertAlmostEqual(out["mass_initial"], out["mass_final"], places=4)

    def test_strict_cfl_raises_and_dam_break_stable(self):
        with self.assertRaises(ValueError):
            simulate_shallow_water(nx=16, ny=16, steps=5, dt=0.3, strict_cfl=True)
        dam = simulate_shallow_water(nx=18, ny=18, steps=30, dt=0.05, preset="dam_break")
        self.assertAlmostEqual(dam["mass_initial"], dam["mass_final"], places=4)

if __name__ == "__main__":
    unittest.main()

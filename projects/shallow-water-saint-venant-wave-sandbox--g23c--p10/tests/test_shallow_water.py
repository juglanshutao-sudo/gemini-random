import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from shallow_water import simulate_shallow_water
class TestShallowWater(unittest.TestCase):
    def test_mass_conservation_and_stability(self):
        out = simulate_shallow_water(nx=24, ny=24, steps=40, dt=0.06)
        self.assertAlmostEqual(out["mass_init"], out["mass_final"], places=3)
        self.assertLess(out["cfl"], 0.7)
        self.assertGreater(out["min_h"], 0.0)
if __name__ == "__main__": unittest.main()

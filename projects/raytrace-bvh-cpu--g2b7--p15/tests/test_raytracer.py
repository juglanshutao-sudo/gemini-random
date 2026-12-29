import math, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import raytracer as rt

class TestRaytracer(unittest.TestCase):
    def test_schlick_tir_on_denser_exit(self):
        # Glass (1.5) to Air (1.0): critical angle sin(theta_c) = 1/1.5 -> cos(theta_c) = sqrt(1 - 4/9) = 0.7453
        F_tir, tir = rt.schlick_fresnel(0.5, 1.5, 1.0)
        self.assertTrue(tir)
        self.assertAlmostEqual(F_tir, 1.0)
        F_norm, tir2 = rt.schlick_fresnel(1.0, 1.0, 1.5)
        self.assertFalse(tir2)
        self.assertAlmostEqual(F_norm, 0.04, places=4)

    def test_bvh_equals_bruteforce(self):
        _, metrics = rt.render_and_benchmark(width=40, height=24)
        self.assertEqual(metrics["equivalence_mismatches"], 0)
        self.assertGreater(metrics["test_reduction_ratio"], 5.0)

if __name__ == "__main__":
    unittest.main()

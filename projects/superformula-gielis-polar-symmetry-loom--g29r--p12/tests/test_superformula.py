import math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from superformula import superformula_radius, export_svg

class TestSuperformula(unittest.TestCase):
    def test_unit_circle_special_case(self):
        # m=4, n1=n2=n3=2 gives exact unit circle r(phi) == 1
        for k in range(16):
            phi = 2.0 * math.pi * k / 16
            self.assertAlmostEqual(superformula_radius(phi, m=4, n1=2, n2=2, n3=2), 1.0, places=9)
        svg = export_svg()
        self.assertTrue(svg.startswith("<svg ") and svg.endswith("</svg>"))

if __name__ == "__main__":
    unittest.main()

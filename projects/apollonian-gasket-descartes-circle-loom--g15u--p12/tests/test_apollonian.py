import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from apollonian_gasket import Circle, descartes_curvatures, descartes_circles, generate_gasket


class TestApollonianGasket(unittest.TestCase):
    def test_descartes_returns_both_symmetric_roots(self):
        c0 = Circle(-1.0, 0.0 + 0.0j)
        c1 = Circle(2.0, -0.5 + 0.0j)
        c2 = Circle(2.0, 0.5 + 0.0j)
        roots = descartes_circles(c0, c1, c2)
        self.assertEqual(len(roots), 2)
        imags = sorted(r.z.imag for r in roots)
        self.assertAlmostEqual(imags[0], -2.0 / 3.0, places=5)
        self.assertAlmostEqual(imags[1], +2.0 / 3.0, places=5)

    def test_generate_gasket_mirror_symmetric_and_non_overlapping(self):
        circles = generate_gasket(max_curvature=40.0, max_circles=250)
        self.assertGreater(len(circles), 50)
        upper = [c for c in circles if c.z.imag > 1e-4]
        lower = [c for c in circles if c.z.imag < -1e-4]
        self.assertEqual(len(upper), len(lower))
        # Verify zero pairwise overlap among positive-curvature circles
        pos = [c for c in circles if c.k > 0]
        for i in range(len(pos)):
            for j in range(i + 1, len(pos)):
                d = abs(pos[i].z - pos[j].z)
                rsum = pos[i].radius + pos[j].radius
                self.assertGreaterEqual(d, rsum - 1e-3)


if __name__ == "__main__":
    unittest.main()

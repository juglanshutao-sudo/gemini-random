import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from kaleidoscope_rosette import apply_symmetry_group


class TestKaleidoscopeRosette(unittest.TestCase):
    def test_group_orbit_counts(self):
        pts = [(0.1, 0.2), (0.4, 0.5)]
        self.assertEqual(len(apply_symmetry_group(pts, 6, "Dn")), 12)
        self.assertEqual(len(apply_symmetry_group(pts, 6, "Cn")), 6)

    def test_invalid_order_raises(self):
        with self.assertRaises(ValueError):
            apply_symmetry_group([(0.0, 0.0)], 0, "Dn")


if __name__ == "__main__":
    unittest.main()

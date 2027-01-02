import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from vasarely_opart import render_vasarely_field


class TestVasarelyOpArt(unittest.TestCase):
    def test_sphere_and_saddle_output_shape_and_contrast(self):
        for mode in ("sphere", "saddle"):
            img = render_vasarely_field(128, freq=14.0, mode=mode)
            self.assertEqual(img.shape, (128, 128, 3))
            self.assertGreater(float(img.max() - img.min()), 0.7)


if __name__ == "__main__":
    unittest.main()

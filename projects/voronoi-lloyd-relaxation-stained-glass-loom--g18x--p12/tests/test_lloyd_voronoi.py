import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lloyd_voronoi import lloyd_relax, polygon_area_centroid, voronoi_cells


class TestLloydVoronoiV2(unittest.TestCase):
    def test_duplicate_sites_and_empty(self):
        dup = np.array([[0.3, 0.3], [0.3, 0.3], [0.7, 0.7]])
        cells = voronoi_cells(dup)
        self.assertAlmostEqual(sum(polygon_area_centroid(c)[0] for c in cells), 1.0, places=6)
        _, d = lloyd_relax(np.empty((0, 2)), steps=3)
        self.assertEqual(d, [])


if __name__ == "__main__":
    unittest.main()

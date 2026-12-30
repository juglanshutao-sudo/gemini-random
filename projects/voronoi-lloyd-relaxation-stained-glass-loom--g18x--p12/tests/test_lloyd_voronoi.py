import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lloyd_voronoi import lloyd_relax, polygon_area_centroid, voronoi_cells


class TestLloydVoronoi(unittest.TestCase):
    def test_area_partition_and_relaxation_convergence(self):
        rng = np.random.default_rng(12)
        sites = rng.uniform(0.05, 0.95, size=(14, 2))
        cells = voronoi_cells(sites)
        total_area = sum(polygon_area_centroid(c)[0] for c in cells)
        self.assertAlmostEqual(total_area, 1.0, places=6)
        _, disps = lloyd_relax(sites, steps=12)
        self.assertLess(disps[-1], disps[0])


if __name__ == "__main__":
    unittest.main()

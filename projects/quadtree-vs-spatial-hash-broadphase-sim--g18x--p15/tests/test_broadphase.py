import random, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from broadphase import AABB, pairs_bruteforce, pairs_quadtree, pairs_spatial_hash, pairs_sweep_and_prune


class TestBroadphase(unittest.TestCase):
    def test_all_engines_match_bruteforce(self):
        rng = random.Random(15)
        boxes = []
        for i in range(90):
            x, y = rng.uniform(0.05, 0.9), rng.uniform(0.05, 0.9)
            w, h = rng.uniform(0.01, 0.06), rng.uniform(0.01, 0.06)
            boxes.append(AABB(i, x, y, x + w, y + h))
        ref = pairs_bruteforce(boxes)
        self.assertEqual(pairs_sweep_and_prune(boxes), ref)
        self.assertEqual(pairs_spatial_hash(boxes, cell_size=0.08), ref)
        self.assertEqual(pairs_quadtree(boxes, bounds=(0.0, 0.0, 1.0, 1.0)), ref)


if __name__ == "__main__":
    unittest.main()

import random, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from broadphase import AABB, pairs_bruteforce, pairs_quadtree, pairs_spatial_hash, pairs_sweep_and_prune


class TestBroadphaseV2(unittest.TestCase):
    def test_oob_and_negative_boxes_preserved(self):
        boxes = [AABB(i, i * 0.05, i * 0.05, i * 0.05 + 0.02, i * 0.05 + 0.02) for i in range(9)]
        boxes += [AABB(9, -0.5, -0.5, -0.2, -0.2), AABB(10, -0.3, -0.3, -0.1, -0.1),
                  AABB(11, 1.5, 1.5, 2.0, 2.0), AABB(12, 1.8, 1.8, 2.2, 2.2)]
        ref = pairs_bruteforce(boxes)
        self.assertEqual(pairs_quadtree(boxes, bounds=(0.0, 0.0, 1.0, 1.0)), ref)
        self.assertEqual(pairs_spatial_hash(boxes, cell_size=0.1), ref)
        self.assertEqual(pairs_sweep_and_prune(boxes), ref)
        with self.assertRaises(ValueError):
            AABB(99, 1.0, 0.0, 0.0, 1.0)


if __name__ == "__main__":
    unittest.main()

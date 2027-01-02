import math, os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from rtree_engine import RTree, BBox


class TestRTreeEngine(unittest.TestCase):
    def test_range_and_knn_match_brute_force(self):
        rng = random.Random(7)
        tree = RTree(max_entries=6, min_entries=2)
        items = []
        for i in range(300):
            x, y = rng.uniform(0, 50), rng.uniform(0, 50)
            b = BBox(x, y, x + rng.uniform(0.2, 2.5), y + rng.uniform(0.2, 2.5))
            items.append((b, i))
            tree.insert(b, i)

        for _ in range(25):
            qx, qy = rng.uniform(0, 40), rng.uniform(0, 40)
            q = BBox(qx, qy, qx + 8.0, qy + 8.0)
            expected = sorted(i for b, i in items if b.intersects(q))
            got = sorted(tree.range_query(q))
            self.assertEqual(got, expected)

        px, py = 25.0, 25.0
        knn_got = [idx for _, idx in tree.knn(px, py, 10)]
        knn_exp = [i for _, i in sorted((math.sqrt(b.min_dist_sq(px, py)), i) for b, i in items)[:10]]
        self.assertEqual(knn_got, knn_exp)


if __name__ == "__main__":
    unittest.main()

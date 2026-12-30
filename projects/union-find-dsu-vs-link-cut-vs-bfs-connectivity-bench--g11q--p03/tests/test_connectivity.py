import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from connectivity import QuickFind, DSU, DynamicBFS, LinkCutTree


class TestConnectivityV2(unittest.TestCase):
    def test_incremental_equivalence(self):
        n = 40
        rng = random.Random(42)
        qf, dsu, lct, bfs = QuickFind(n), DSU(n), LinkCutTree(n), DynamicBFS(n)
        for _ in range(120):
            u, v = rng.randrange(n), rng.randrange(n)
            c1, c2, c3, c4 = qf.connected(u, v), dsu.connected(u, v), lct.connected(u, v), bfs.connected(u, v)
            self.assertEqual((c1, c2, c3), (c2, c3, c4))
            if not c1 and rng.random() < 0.5:
                qf.union(u, v); dsu.union(u, v); lct.link(u, v); bfs.link(u, v)

    def test_dynamic_link_cut_matches_bfs_fuzz(self):
        n = 35
        rng = random.Random(99)
        lct, bfs = LinkCutTree(n), DynamicBFS(n)
        edges = []
        for _ in range(300):
            r = rng.random()
            if r < 0.4:
                u, v = rng.randrange(n), rng.randrange(n)
                if u != v and not bfs.connected(u, v):
                    self.assertTrue(lct.link(u, v))
                    self.assertTrue(bfs.link(u, v))
                    edges.append((u, v))
            elif r < 0.65 and edges:
                u, v = edges.pop(rng.randrange(len(edges)))
                self.assertTrue(lct.cut(u, v))
                self.assertTrue(bfs.cut(u, v))
            else:
                u, v = rng.randrange(n), rng.randrange(n)
                self.assertEqual(lct.connected(u, v), bfs.connected(u, v))

    def test_edge_cases_and_bounds(self):
        for cls in (QuickFind, DSU, DynamicBFS, LinkCutTree):
            ds = cls(5)
            with self.assertRaises(IndexError):
                ds.connected(-1, 4)
            with self.assertRaises(IndexError):
                ds.connected(0, 5)
        bfs = DynamicBFS(5)
        self.assertFalse(bfs.link(0, 0))
        self.assertFalse(bfs.cut(0, 0))
        lct = LinkCutTree(5)
        self.assertFalse(lct.cut(0, 1))  # non-existent edge
        lct.link(0, 1); lct.link(1, 2)
        lct.make_root(2)
        self.assertEqual(lct.find_root(0), 2)
        self.assertEqual(lct.find_root(2), 2)


if __name__ == "__main__":
    unittest.main()

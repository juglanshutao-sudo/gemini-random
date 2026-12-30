import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from connectivity import QuickFind, DSU, DynamicBFS, LinkCutTree


class TestConnectivity(unittest.TestCase):
    def test_incremental_equivalence(self):
        n = 40
        rng = random.Random(42)
        qf, dsu, lct, bfs = QuickFind(n), DSU(n), LinkCutTree(n), DynamicBFS(n)
        for _ in range(120):
            u, v = rng.randrange(n), rng.randrange(n)
            if rng.random() < 0.4:
                c1 = qf.connected(u, v)
                c2 = dsu.connected(u, v)
                c3 = lct.connected(u, v)
                c4 = bfs.connected(u, v)
                self.assertEqual(c1, c2)
                self.assertEqual(c2, c3)
                self.assertEqual(c3, c4)
                if not c1:
                    qf.union(u, v)
                    dsu.union(u, v)
                    lct.link(u, v)
                    bfs.link(u, v)

    def test_dynamic_link_cut_matches_bfs_fuzz(self):
        n = 35
        rng = random.Random(99)
        lct = LinkCutTree(n)
        bfs = DynamicBFS(n)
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


if __name__ == "__main__":
    unittest.main()

import random
import unittest
from src.scc_algos import tarjan_scc, kosaraju_scc, gabow_scc, naive_bfs_scc


class TestSCCAlgos(unittest.TestCase):
    def test_empty_and_single(self):
        for fn in (tarjan_scc, kosaraju_scc, gabow_scc, naive_bfs_scc):
            self.assertEqual(fn(0, []), [])
            self.assertEqual(fn(1, []), [[0]])
            self.assertEqual(fn(1, [(0, 0)]), [[0]])

    def test_known_graph(self):
        edges = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 3), (4, 5)]
        expected = [[0, 1, 2], [3, 4], [5]]
        for fn in (tarjan_scc, kosaraju_scc, gabow_scc, naive_bfs_scc):
            self.assertEqual(fn(6, edges), expected)

    def test_generator_input(self):
        def gen():
            yield (0, 1)
            yield (1, 0)
            yield (1, 2)
        for fn in (tarjan_scc, kosaraju_scc, gabow_scc, naive_bfs_scc):
            self.assertEqual(fn(3, gen()), [[0, 1], [2]])

    def test_random_agreement(self):
        rng = random.Random(20270101)
        for n in (5, 25, 60):
            for p in (0.04, 0.15, 0.35):
                edges = [(u, v) for u in range(n) for v in range(n) if u != v and rng.random() < p]
                ref = tarjan_scc(n, edges)
                self.assertEqual(kosaraju_scc(n, edges), ref)
                self.assertEqual(gabow_scc(n, edges), ref)
                self.assertEqual(naive_bfs_scc(n, edges), ref)

    def test_deep_chain_no_recursion_error(self):
        n = 1500
        edges = [(i, i + 1) for i in range(n - 1)] + [(n - 1, 0)]
        for fn in (tarjan_scc, kosaraju_scc, gabow_scc):
            res = fn(n, edges)
            self.assertEqual(len(res), 1)
            self.assertEqual(len(res[0]), n)


    def test_bool_endpoint_rejected(self):
        with self.assertRaises(ValueError):
            tarjan_scc(3, [(True, 0)])


if __name__ == "__main__":
    unittest.main()

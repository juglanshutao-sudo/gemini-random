import heapq, random, unittest
from src.pq_engines import FibonacciHeap, DaryHeap


class TestMeldableDecreaseKeyPQ(unittest.TestCase):
    def test_dijkstra_equivalence(self):
        rng = random.Random(42)
        n = 40
        adj = {i: [] for i in range(n)}
        for u in range(n):
            for v in range(n):
                if u != v and rng.random() < 0.25:
                    adj[u].append((v, rng.uniform(1.0, 20.0)))

        dist_ref = [float("inf")] * n
        dist_ref[0] = 0.0
        pq = [(0.0, 0)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist_ref[u]:
                continue
            for v, w in adj[u]:
                if d + w < dist_ref[v]:
                    dist_ref[v] = d + w
                    heapq.heappush(pq, (dist_ref[v], v))

        fh = FibonacciHeap()
        nodes = {i: fh.push(0.0 if i == 0 else float("inf"), i) for i in range(n)}
        dist_f = [float("inf")] * n
        dist_f[0] = 0.0
        while len(fh):
            d, u = fh.pop()
            for v, w in adj[u]:
                if d + w < dist_f[v]:
                    dist_f[v] = d + w
                    fh.decrease_key(nodes[v], dist_f[v])

        dh = DaryHeap(d=4)
        for i in range(n):
            dh.push(0.0 if i == 0 else float("inf"), i)
        dist_d = [float("inf")] * n
        dist_d[0] = 0.0
        while len(dh):
            d, u = dh.pop()
            for v, w in adj[u]:
                if d + w < dist_d[v]:
                    dist_d[v] = d + w
                    dh.decrease_key(v, dist_d[v])

        for i in range(n):
            self.assertAlmostEqual(dist_f[i], dist_ref[i], places=10)
            self.assertAlmostEqual(dist_d[i], dist_ref[i], places=10)

    def test_popped_foreign_and_nan_guards(self):
        h1, h2 = FibonacciHeap(), FibonacciHeap()
        n1 = h1.push(10.0, "a")
        h1.pop()
        with self.assertRaises(ValueError):
            h1.decrease_key(n1, 1.0)
        n2 = h1.push(5.0, "b")
        with self.assertRaises(ValueError):
            h2.decrease_key(n2, 1.0)
        with self.assertRaises(ValueError):
            h1.decrease_key(n2, float("nan"))

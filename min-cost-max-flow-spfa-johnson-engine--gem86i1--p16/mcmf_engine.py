#!/usr/bin/env python3
"""Min-Cost Max-Flow Engine: Successive Shortest Path with Johnson-Potential Dijkstra vs SPFA.

Cross-verifies exact (flow, min_cost) equivalence on 200 random directed networks
(including parallel edges, negative initial costs, disconnected graphs, and negative-cycle detection).
"""
import heapq, random, time
from collections import deque

INF = 10**18


class MinCostMaxFlow:
    def __init__(self, n: int):
        self.n = n
        self.adj = [[] for _ in range(n)]

    def add_edge(self, u: int, v: int, cap: int, cost: int):
        fwd = [v, cap, cost, len(self.adj[v])]
        rev = [u, 0, -cost, len(self.adj[u])]
        self.adj[u].append(fwd)
        self.adj[v].append(rev)

    def _clone(self):
        g = MinCostMaxFlow(self.n)
        for u in range(self.n):
            g.adj[u] = [e[:] for e in self.adj[u]]
        return g

    def solve_spfa(self, s: int, t: int):
        g = self._clone()
        n = g.n
        total_flow, total_cost = 0, 0
        while True:
            dist = [INF] * n
            in_q = [False] * n
            relax_cnt = [0] * n
            pv = [-1] * n
            pe = [-1] * n
            dist[s] = 0
            q = deque([s])
            in_q[s] = True
            while q:
                u = q.popleft()
                in_q[u] = False
                du = dist[u]
                for idx, (v, cap, cost, _) in enumerate(g.adj[u]):
                    if cap > 0 and du + cost < dist[v]:
                        dist[v] = du + cost
                        pv[v] = u
                        pe[v] = idx
                        relax_cnt[v] += 1
                        if relax_cnt[v] >= n:
                            raise ValueError("Negative cost cycle detected")
                        if not in_q[v]:
                            q.append(v)
                            in_q[v] = True
            if dist[t] == INF:
                break
            f = INF
            v = t
            while v != s:
                u = pv[v]
                f = min(f, g.adj[u][pe[v]][1])
                v = u
            v = t
            while v != s:
                u = pv[v]
                e = g.adj[u][pe[v]]
                e[1] -= f
                g.adj[v][e[3]][1] += f
                v = u
            total_flow += f
            total_cost += f * dist[t]
        return total_flow, total_cost

    def solve_johnson_dijkstra(self, s: int, t: int):
        g = self._clone()
        n = g.n
        pot = [INF] * n
        pot[s] = 0
        in_q = [False] * n
        q = deque([s])
        in_q[s] = True
        relax_cnt = [0] * n
        while q:
            u = q.popleft()
            in_q[u] = False
            for v, cap, cost, _ in g.adj[u]:
                if cap > 0 and pot[u] + cost < pot[v]:
                    pot[v] = pot[u] + cost
                    relax_cnt[v] += 1
                    if relax_cnt[v] >= n:
                        raise ValueError("Negative cost cycle detected")
                    if not in_q[v]:
                        q.append(v)
                        in_q[v] = True
        for i in range(n):
            if pot[i] == INF:
                pot[i] = 0

        total_flow, total_cost = 0, 0
        while True:
            dist = [INF] * n
            pv = [-1] * n
            pe = [-1] * n
            dist[s] = 0
            pq = [(0, s)]
            while pq:
                d, u = heapq.heappop(pq)
                if d != dist[u]:
                    continue
                pu = pot[u]
                for idx, (v, cap, cost, _) in enumerate(g.adj[u]):
                    if cap > 0:
                        nd = d + cost + pu - pot[v]
                        if nd < dist[v]:
                            dist[v] = nd
                            pv[v] = u
                            pe[v] = idx
                            heapq.heappush(pq, (nd, v))
            if dist[t] == INF:
                break
            for i in range(n):
                if dist[i] < INF:
                    pot[i] += dist[i]
            f = INF
            v = t
            while v != s:
                u = pv[v]
                f = min(f, g.adj[u][pe[v]][1])
                v = u
            v = t
            while v != s:
                u = pv[v]
                e = g.adj[u][pe[v]]
                e[1] -= f
                g.adj[v][e[3]][1] += f
                v = u
            total_flow += f
            total_cost += f * pot[t]
        return total_flow, total_cost


def run_fuzz_and_bench():
    # 0a. Edge case: disconnected graph -> (0, 0)
    dg = MinCostMaxFlow(4)
    dg.add_edge(0, 1, 5, 2)
    dg.add_edge(2, 3, 5, 2)
    assert dg.solve_spfa(0, 3) == (0, 0) and dg.solve_johnson_dijkstra(0, 3) == (0, 0)

    # 0b. Edge case: reachable negative-cost cycle raises ValueError in both solvers
    ng = MinCostMaxFlow(4)
    ng.add_edge(0, 1, 5, 1)
    ng.add_edge(1, 2, 5, -3)
    ng.add_edge(2, 1, 5, 1)
    ng.add_edge(2, 3, 5, 1)
    for fn in (ng.solve_spfa, ng.solve_johnson_dijkstra):
        try:
            fn(0, 3)
            raise AssertionError("Expected ValueError for negative cost cycle")
        except ValueError:
            pass

    rng = random.Random(20270101)
    # 1. Exact cross-verification on 200 random DAG & general networks
    for trial in range(200):
        n = rng.randint(6, 18)
        m = rng.randint(n, n * 3)
        g = MinCostMaxFlow(n)
        for _ in range(m):
            u = rng.randrange(0, n - 1)
            v = rng.randrange(u + 1, n)
            cap = rng.randint(1, 20)
            cost = rng.randint(-15, 40) if trial % 4 == 0 else rng.randint(0, 50)
            g.add_edge(u, v, cap, cost)
        if trial % 4 != 0:
            for _ in range(n // 2):
                u = rng.randrange(1, n - 1)
                v = rng.randrange(0, u)
                g.add_edge(u, v, rng.randint(1, 10), rng.randint(1, 30))
        f1, c1 = g.solve_spfa(0, n - 1)
        f2, c2 = g.solve_johnson_dijkstra(0, n - 1)
        assert (f1, c1) == (f2, c2), f"Trial {trial} mismatch: SPFA=({f1},{c1}) vs Johnson=({f2},{c2})"

    # 2. Microbenchmark on larger layered network (n=60, m=240)
    bg = MinCostMaxFlow(60)
    for _ in range(240):
        u = rng.randrange(0, 59)
        v = rng.randrange(u + 1, 60)
        bg.add_edge(u, v, rng.randint(1, 15), rng.randint(1, 100))
    t0 = time.perf_counter()
    f_spfa, c_spfa = bg.solve_spfa(0, 59)
    t_spfa = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    f_jd, c_jd = bg.solve_johnson_dijkstra(0, 59)
    t_jd = (time.perf_counter() - t0) * 1000
    assert (f_spfa, c_spfa) == (f_jd, c_jd)
    print(f"MCMF_200_TRIALS_PASS flow={f_jd} min_cost={c_jd} spfa_ms={t_spfa:.3f} johnson_dijkstra_ms={t_jd:.3f}")


if __name__ == "__main__":
    run_fuzz_and_bench()

"""Graph Steiner Tree algorithms:
1. Exact Dreyfus-Wagner DP (1971)
2. Kou-Markowsky-Berman (KMB 1981) 2-approximation via metric closure
3. Mehlhorn (1988) O(|E| + |V| log |V|) Voronoi fast 2-approximation
4. Takahashi-Matsuyama (1980) greedy shortest-path terminal growth
"""
from __future__ import annotations
import heapq
import math
import random
from typing import Dict, List, Sequence, Set, Tuple

AdjList = List[List[Tuple[int, float]]]
Edge = Tuple[int, int, float]


def dijkstra_with_parent(adj: AdjList, src: int) -> Tuple[List[float], List[int]]:
    n = len(adj)
    dist = [math.inf] * n
    parent = [-1] * n
    dist[src] = 0.0
    pq: List[Tuple[float, int]] = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heapq.heappush(pq, (nd, v))
    return dist, parent


def _kruskal_mst(nodes: Sequence[int], edges: List[Edge]) -> List[Edge]:
    parent = {u: u for u in nodes}

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    mst: List[Edge] = []
    for u, v, w in sorted(edges, key=lambda e: e[2]):
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            mst.append((u, v, w))
    return mst


def _prune_non_terminal_leaves(edges: List[Edge], terminals: Set[int]) -> List[Edge]:
    """Iteratively prune degree-1 vertices that are not terminals."""
    adj: Dict[int, Dict[int, float]] = {}
    for u, v, w in edges:
        adj.setdefault(u, {})[v] = w
        adj.setdefault(v, {})[u] = w
    changed = True
    while changed:
        changed = False
        for u in list(adj.keys()):
            if u not in terminals and len(adj[u]) == 1:
                v = next(iter(adj[u]))
                del adj[v][u]
                del adj[u]
                changed = True
    seen: Set[Tuple[int, int]] = set()
    out: List[Edge] = []
    for u, nbrs in adj.items():
        for v, w in nbrs.items():
            key = (u, v) if u < v else (v, u)
            if key not in seen:
                seen.add(key)
                out.append((key[0], key[1], w))
    return out


def verify_steiner_tree(n: int, edges: List[Edge], terminals: Sequence[int]) -> bool:
    """Verify that edges form a connected subgraph spanning all terminals."""
    if not terminals:
        return True
    adj: Dict[int, List[int]] = {}
    for u, v, _ in edges:
        adj.setdefault(u, []).append(v)
        adj.setdefault(v, []).append(u)
    start = terminals[0]
    if start not in adj and len(terminals) > 1:
        return False
    vis = {start}
    stack = [start]
    while stack:
        u = stack.pop()
        for v in adj.get(u, []):
            if v not in vis:
                vis.add(v)
                stack.append(v)
    return all(t in vis for t in terminals)


def _edge_weight_map(adj: AdjList) -> Dict[Tuple[int, int], float]:
    emap: Dict[Tuple[int, int], float] = {}
    for u, nbrs in enumerate(adj):
        for v, w in nbrs:
            key = (u, v) if u < v else (v, u)
            if key not in emap or w < emap[key]:
                emap[key] = w
    return emap


def _finalize_from_subgraph_nodes(adj: AdjList, sub_nodes: Set[int], terminals: Sequence[int]) -> Tuple[float, List[Edge]]:
    emap = _edge_weight_map(adj)
    sub_edges = [(u, v, w) for (u, v), w in emap.items() if u in sub_nodes and v in sub_nodes]
    mst = _kruskal_mst(list(sub_nodes), sub_edges)
    pruned = _prune_non_terminal_leaves(mst, set(terminals))
    return sum(w for _, _, w in pruned), pruned


def steiner_kmb(adj: AdjList, terminals: Sequence[int]) -> Tuple[float, List[Edge]]:
    """Kou-Markowsky-Berman (1981) metric-closure 2-approximation."""
    t_list = list(dict.fromkeys(terminals))
    if len(t_list) <= 1:
        return 0.0, []
    dists: Dict[int, List[float]] = {}
    parents: Dict[int, List[int]] = {}
    for t in t_list:
        d, p = dijkstra_with_parent(adj, t)
        dists[t] = d
        parents[t] = p

    mc_edges: List[Edge] = []
    for i in range(len(t_list)):
        ti = t_list[i]
        for j in range(i + 1, len(t_list)):
            tj = t_list[j]
            mc_edges.append((ti, tj, dists[ti][tj]))

    mc_mst = _kruskal_mst(t_list, mc_edges)
    sub_nodes: Set[int] = set(t_list)
    for u, v, _ in mc_mst:
        cur = v
        p = parents[u]
        while cur != -1 and cur != u:
            sub_nodes.add(cur)
            cur = p[cur]
        sub_nodes.add(u)
    return _finalize_from_subgraph_nodes(adj, sub_nodes, t_list)


def steiner_mehlhorn(adj: AdjList, terminals: Sequence[int]) -> Tuple[float, List[Edge]]:
    """Mehlhorn (1988) O(|E| + |V| log |V|) Voronoi-region fast 2-approximation."""
    t_list = list(dict.fromkeys(terminals))
    if len(t_list) <= 1:
        return 0.0, []
    n = len(adj)
    dist = [math.inf] * n
    owner = [-1] * n
    parent = [-1] * n
    pq: List[Tuple[float, int]] = []
    for t in t_list:
        dist[t] = 0.0
        owner[t] = t
        heapq.heappush(pq, (0.0, t))

    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                owner[v] = owner[u]
                parent[v] = u
                heapq.heappush(pq, (nd, v))

    # Build sparse Voronoi-boundary graph among terminals
    best_between: Dict[Tuple[int, int], Tuple[float, int, int]] = {}
    for u in range(n):
        ou = owner[u]
        for v, w in adj[u]:
            ov = owner[v]
            if ou != ov and ou != -1 and ov != -1:
                key = (ou, ov) if ou < ov else (ov, ou)
                cand = dist[u] + w + dist[v]
                if key not in best_between or cand < best_between[key][0]:
                    best_between[key] = (cand, u, v)

    v_edges = [(k[0], k[1], val[0]) for k, val in best_between.items()]
    v_mst = _kruskal_mst(t_list, v_edges)

    sub_nodes: Set[int] = set(t_list)
    for ta, tb, _ in v_mst:
        key = (ta, tb) if ta < tb else (tb, ta)
        _, u, v = best_between[key]
        for node in (u, v):
            cur = node
            while cur != -1:
                sub_nodes.add(cur)
                cur = parent[cur]
    return _finalize_from_subgraph_nodes(adj, sub_nodes, t_list)


def steiner_takahashi_matsuyama(adj: AdjList, terminals: Sequence[int]) -> Tuple[float, List[Edge]]:
    """Takahashi-Matsuyama (1980) greedy shortest-path terminal-growth heuristic."""
    t_list = list(dict.fromkeys(terminals))
    if len(t_list) <= 1:
        return 0.0, []
    tree_nodes: Set[int] = {t_list[0]}
    remaining: Set[int] = set(t_list[1:])

    while remaining:
        # Multi-source Dijkstra from current tree_nodes
        n = len(adj)
        dist = [math.inf] * n
        parent = [-1] * n
        pq: List[Tuple[float, int]] = []
        for s in tree_nodes:
            dist[s] = 0.0
            heapq.heappush(pq, (0.0, s))
        chosen = -1
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            if u in remaining:
                chosen = u
                break
            for v, w in adj[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    parent[v] = u
                    heapq.heappush(pq, (nd, v))
        if chosen == -1:
            break
        remaining.remove(chosen)
        cur = chosen
        while cur != -1:
            tree_nodes.add(cur)
            cur = parent[cur]
    return _finalize_from_subgraph_nodes(adj, tree_nodes, t_list)


def steiner_dreyfus_wagner(adj: AdjList, terminals: Sequence[int]) -> float:
    """Exact minimum Steiner tree weight via Dreyfus-Wagner DP O(3^k n + 2^k n^2)."""
    t_list = list(dict.fromkeys(terminals))
    k = len(t_list)
    if k <= 1:
        return 0.0
    n = len(adj)
    INF = math.inf
    # dp[mask][v] = min cost of Steiner tree connecting terminals in mask + vertex v
    dp = [[INF] * n for _ in range(1 << k)]
    for i, t in enumerate(t_list):
        dp[1 << i][t] = 0.0

    for mask in range(1, 1 << k):
        # 1. Merge proper submasks at each vertex v
        sub = (mask - 1) & mask
        while sub:
            other = mask ^ sub
            if sub <= other:
                d_sub = dp[sub]
                d_oth = dp[other]
                d_cur = dp[mask]
                for v in range(n):
                    cand = d_sub[v] + d_oth[v]
                    if cand < d_cur[v]:
                        d_cur[v] = cand
            sub = (sub - 1) & mask

        # 2. Relax along graph edges using Dijkstra
        d_cur = dp[mask]
        pq: List[Tuple[float, int]] = [(d_cur[v], v) for v in range(n) if d_cur[v] < INF]
        heapq.heapify(pq)
        while pq:
            d, u = heapq.heappop(pq)
            if d > d_cur[u]:
                continue
            for v, w in adj[u]:
                nd = d + w
                if nd < d_cur[v]:
                    d_cur[v] = nd
                    heapq.heappush(pq, (nd, v))

    return min(dp[(1 << k) - 1])


def generate_random_geometric_graph(n: int, radius: float, seed: int) -> AdjList:
    """Generate a guaranteed-connected weighted random geometric graph on [0, 1]^2."""
    rng = random.Random(seed)
    pts = [(rng.random(), rng.random()) for _ in range(n)]
    adj: AdjList = [[] for _ in range(n)]
    # Add edges within radius
    edge_set: Set[Tuple[int, int]] = set()
    for i in range(n):
        for j in range(i + 1, n):
            d = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
            if d <= radius:
                adj[i].append((j, d))
                adj[j].append((i, d))
                edge_set.add((i, j))
    # Ensure connectivity via nearest-neighbor spanning backbone
    for i in range(1, n):
        best_j = min(range(i), key=lambda j: math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]))
        key = (best_j, i)
        if key not in edge_set:
            d = math.hypot(pts[i][0] - pts[best_j][0], pts[i][1] - pts[best_j][1])
            adj[best_j].append((i, d))
            adj[i].append((best_j, d))
            edge_set.add(key)
    return adj


def generate_random_weighted_er_graph(n: int, p: float, seed: int) -> AdjList:
    """Generate a connected non-Euclidean Erdos-Renyi graph with heavy-tailed edge weights."""
    rng = random.Random(seed)
    adj: AdjList = [[] for _ in range(n)]
    edges_seen: Set[Tuple[int, int]] = set()
    # Random spanning tree backbone first
    for i in range(1, n):
        j = rng.randrange(0, i)
        w = rng.uniform(1.0, 20.0)
        adj[i].append((j, w))
        adj[j].append((i, w))
        edges_seen.add((j, i))
    for i in range(n):
        for j in range(i + 1, n):
            if (i, j) not in edges_seen and rng.random() < p:
                w = rng.uniform(1.0, 20.0)
                adj[i].append((j, w))
                adj[j].append((i, w))
                edges_seen.add((i, j))
    return adj

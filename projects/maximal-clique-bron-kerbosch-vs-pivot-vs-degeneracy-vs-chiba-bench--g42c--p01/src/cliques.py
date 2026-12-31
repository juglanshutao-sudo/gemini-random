import numpy as np


def make_erdos_renyi_graph(n: int, density: float, seed: int) -> list[set[int]]:
    if not isinstance(n, int) or n < 1:
        raise ValueError("n must be >= 1")
    if not (0.0 <= density <= 1.0):
        raise ValueError("density must be in [0, 1]")
    rng = np.random.default_rng(seed)
    adj: list[set[int]] = [set() for _ in range(n)]
    for u in range(n):
        probs = rng.random(n - u - 1)
        for offset, p in enumerate(probs):
            if p < density:
                v = u + 1 + offset
                adj[u].add(v)
                adj[v].add(u)
    return adj


def make_clustered_graph(n: int, k_clusters: int, p_in: float, p_out: float, seed: int) -> list[set[int]]:
    if not isinstance(n, int) or n < 1:
        raise ValueError("n must be >= 1")
    if not isinstance(k_clusters, int) or k_clusters < 1:
        raise ValueError("k_clusters must be >= 1")
    if not (0.0 <= p_in <= 1.0 and 0.0 <= p_out <= 1.0):
        raise ValueError("p_in and p_out must be in [0, 1]")
    rng = np.random.default_rng(seed)
    adj: list[set[int]] = [set() for _ in range(n)]
    clusters = [i % k_clusters for i in range(n)]
    for u in range(n):
        for v in range(u + 1, n):
            prob = p_in if clusters[u] == clusters[v] else p_out
            if rng.random() < prob:
                adj[u].add(v)
                adj[v].add(u)
    return adj


def _sanitize_adj(adj: list[set[int]]) -> list[set[int]]:
    """Strip self-loops and enforce undirected symmetry on valid vertex indices."""
    n = len(adj)
    clean: list[set[int]] = [set() for _ in range(n)]
    for u, nbrs in enumerate(adj):
        for v in nbrs:
            if 0 <= v < n and v != u:
                clean[u].add(v)
                clean[v].add(u)
    return clean


def graph_edge_density(adj: list[set[int]]) -> float:
    n = len(adj)
    if n < 2:
        return 0.0
    edges = sum(len(s) for s in adj) // 2
    return float(2 * edges) / float(n * (n - 1))


def bk_naive(adj: list[set[int]]) -> tuple[int, int]:
    """Basic Bron-Kerbosch without pivoting (fair count-only signature)."""
    clean = _sanitize_adj(adj)
    n = len(clean)
    if n == 0:
        return 0, 0
    cliques = 0
    calls = 0

    def rec(P: set[int], X: set[int]):
        nonlocal cliques, calls
        calls += 1
        if not P and not X:
            cliques += 1
            return
        for v in list(P):
            rec(P & clean[v], X & clean[v])
            P.remove(v)
            X.add(v)

    rec(set(range(n)), set())
    return cliques, calls


def bk_tomita_pivot(adj: list[set[int]]) -> tuple[int, int]:
    """Bron-Kerbosch with Tomita maximum-degree pivot selection."""
    clean = _sanitize_adj(adj)
    n = len(clean)
    if n == 0:
        return 0, 0
    cliques = 0
    calls = 0

    def rec(P: set[int], X: set[int]):
        nonlocal cliques, calls
        calls += 1
        if not P and not X:
            cliques += 1
            return
        union_px = P | X
        pivot = max(union_px, key=lambda u: len(P & clean[u]))
        for v in list(P - clean[pivot]):
            rec(P & clean[v], X & clean[v])
            P.remove(v)
            X.add(v)

    rec(set(range(n)), set())
    return cliques, calls


def _degeneracy_order(adj: list[set[int]]) -> list[int]:
    n = len(adj)
    deg = [len(adj[u]) for u in range(n)]
    buckets: list[set[int]] = [set() for _ in range(n)]
    for u, d in enumerate(deg):
        buckets[d].add(u)
    order: list[int] = []
    removed = [False] * n
    min_d = 0
    for _ in range(n):
        while min_d < n and not buckets[min_d]:
            min_d += 1
        u = buckets[min_d].pop()
        removed[u] = True
        order.append(u)
        for v in adj[u]:
            if not removed[v]:
                d = deg[v]
                buckets[d].remove(v)
                deg[v] = d - 1
                buckets[d - 1].add(v)
                if d - 1 < min_d:
                    min_d = d - 1
    return order


def bk_degeneracy_pivot(adj: list[set[int]]) -> tuple[int, int]:
    """Eppstein-Loffler-Strash outer degeneracy ordering + inner Tomita pivoting."""
    clean = _sanitize_adj(adj)
    n = len(clean)
    if n == 0:
        return 0, 0
    order = _degeneracy_order(clean)
    pos = {v: i for i, v in enumerate(order)}
    cliques = 0
    calls = 0

    def rec(P: set[int], X: set[int]):
        nonlocal cliques, calls
        calls += 1
        if not P and not X:
            cliques += 1
            return
        union_px = P | X
        pivot = max(union_px, key=lambda u: len(P & clean[u]))
        for v in list(P - clean[pivot]):
            rec(P & clean[v], X & clean[v])
            P.remove(v)
            X.add(v)

    for v in order:
        pv = pos[v]
        P = {u for u in clean[v] if pos[u] > pv}
        X = {u for u in clean[v] if pos[u] < pv}
        rec(P, X)
    return cliques, calls


def bk_bitmask_degeneracy_pivot(adj: list[set[int]]) -> tuple[int, int]:
    """Bitset-accelerated degeneracy-ordered Bron-Kerbosch with Tomita pivoting."""
    clean = _sanitize_adj(adj)
    n = len(clean)
    if n == 0:
        return 0, 0
    order = _degeneracy_order(clean)
    pos = {v: i for i, v in enumerate(order)}
    masks = [0] * n
    for u in range(n):
        pu = pos[u]
        m = 0
        for v in clean[u]:
            m |= 1 << pos[v]
        masks[pu] = m

    cliques = 0
    calls = 0

    def rec(P: int, X: int):
        nonlocal cliques, calls
        calls += 1
        if P == 0 and X == 0:
            cliques += 1
            return
        ux = P | X
        best_u = -1
        best_cnt = -1
        tmp = ux
        while tmp:
            lsb = tmp & -tmp
            u = lsb.bit_length() - 1
            cnt = (P & masks[u]).bit_count()
            if cnt > best_cnt:
                best_cnt = cnt
                best_u = u
            tmp ^= lsb
        cand = P & ~masks[best_u]
        while cand:
            lsb = cand & -cand
            v = lsb.bit_length() - 1
            mv = masks[v]
            rec(P & mv, X & mv)
            P ^= lsb
            X |= lsb
            cand ^= lsb

    for i in range(n):
        m = masks[i]
        later_mask = ~((1 << (i + 1)) - 1)
        earlier_mask = (1 << i) - 1
        rec(m & later_mask, m & earlier_mask)
    return cliques, calls


# Backward-compatible alias
bk_bitmask_chiba_order = bk_bitmask_degeneracy_pivot

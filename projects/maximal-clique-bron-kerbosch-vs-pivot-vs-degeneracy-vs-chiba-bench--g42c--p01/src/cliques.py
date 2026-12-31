import numpy as np


def make_undirected_graph(n: int, density: float, seed: int) -> list[set[int]]:
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError("n must be an integer >= 1")
    rng = np.random.default_rng(seed)
    adj: list[set[int]] = [set() for _ in range(n)]
    for u in range(n):
        for v in range(u + 1, n):
            if rng.random() < density:
                adj[u].add(v)
                adj[v].add(u)
    return adj


def make_clustered_graph(n: int, k_clusters: int, p_in: float, p_out: float, seed: int) -> list[set[int]]:
    rng = np.random.default_rng(seed)
    adj: list[set[int]] = [set() for _ in range(n)]
    for u in range(n):
        cu = u % k_clusters
        for v in range(u + 1, n):
            p = p_in if cu == (v % k_clusters) else p_out
            if rng.random() < p:
                adj[u].add(v)
                adj[v].add(u)
    return adj


def bk_naive(adj: list[set[int]]) -> tuple[int, int]:
    """Basic Bron-Kerbosch without pivoting. Returns (num_cliques, recursive_calls)."""
    n = len(adj)
    cliques = 0
    calls = 0

    def rec(R: set[int], P: set[int], X: set[int]) -> None:
        nonlocal cliques, calls
        calls += 1
        if not P and not X:
            cliques += 1
            return
        for v in list(P):
            nv = adj[v]
            rec(R | {v}, P & nv, X & nv)
            P.remove(v)
            X.add(v)

    rec(set(), set(range(n)), set())
    return cliques, calls


def bk_tomita_pivot(adj: list[set[int]]) -> tuple[int, int]:
    """Bron-Kerbosch with Tomita maximum-degree pivot in P U X."""
    n = len(adj)
    cliques = 0
    calls = 0

    def rec(R: set[int], P: set[int], X: set[int]) -> None:
        nonlocal cliques, calls
        calls += 1
        if not P and not X:
            cliques += 1
            return
        ux = P | X
        pivot = max(ux, key=lambda u: len(P & adj[u]))
        for v in list(P - adj[pivot]):
            nv = adj[v]
            rec(R | {v}, P & nv, X & nv)
            P.remove(v)
            X.add(v)

    rec(set(), set(range(n)), set())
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
        v = buckets[min_d].pop()
        removed[v] = True
        order.append(v)
        for u in adj[v]:
            if not removed[u]:
                du = deg[u]
                buckets[du].remove(u)
                deg[u] = du - 1
                buckets[du - 1].add(u)
                if du - 1 < min_d:
                    min_d = du - 1
    return order


def bk_degeneracy_pivot(adj: list[set[int]]) -> tuple[int, int]:
    """Eppstein-Loffler-Strash degeneracy ordering + Tomita pivot."""
    n = len(adj)
    if n == 0:
        return 1, 1
    order = _degeneracy_order(adj)
    pos = {v: i for i, v in enumerate(order)}
    cliques = 0
    calls = 0

    def rec(P: set[int], X: set[int]) -> None:
        nonlocal cliques, calls
        calls += 1
        if not P and not X:
            cliques += 1
            return
        ux = P | X
        pivot = max(ux, key=lambda u: len(P & adj[u]))
        for v in list(P - adj[pivot]):
            nv = adj[v]
            rec(P & nv, X & nv)
            P.remove(v)
            X.add(v)

    for v in order:
        pv = pos[v]
        P = {u for u in adj[v] if pos[u] > pv}
        X = {u for u in adj[v] if pos[u] < pv}
        rec(P, X)
    return cliques, calls


def bk_bitmask_chiba_order(adj: list[set[int]]) -> tuple[int, int]:
    """Degeneracy-ordered bitset Bron-Kerbosch with Tomita pivot (Chiba-Nishizeki arboricity order)."""
    n = len(adj)
    if n == 0:
        return 1, 1
    order = _degeneracy_order(adj)
    pos = {v: i for i, v in enumerate(order)}
    # Reindex adjacency bitmasks in degeneracy order
    masks = [0] * n
    for v in range(n):
        pv = pos[v]
        m = 0
        for u in adj[v]:
            m |= 1 << pos[u]
        masks[pv] = m

    cliques = 0
    calls = 0

    def rec(P: int, X: int) -> None:
        nonlocal cliques, calls
        calls += 1
        if P == 0 and X == 0:
            cliques += 1
            return
        ux = P | X
        best_u = -1
        best_c = -1
        tmp = ux
        while tmp:
            lsb = tmp & -tmp
            u = lsb.bit_length() - 1
            c = (P & masks[u]).bit_count()
            if c > best_c:
                best_c = c
                best_u = u
            tmp ^= lsb
        cand = P & ~masks[best_u]
        while cand:
            lsb = cand & -cand
            v = lsb.bit_length() - 1
            mv = masks[v]
            rec(P & mv, X & mv)
            P &= ~lsb
            X |= lsb
            cand ^= lsb

    for i in range(n):
        mi = masks[i]
        later = ~((1 << (i + 1)) - 1)
        earlier = (1 << i) - 1
        rec(mi & later, mi & earlier)
    return cliques, calls

import heapq
import math
import numpy as np


def _validate_n(n: int) -> None:
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be a non-negative integer")


def _validate_edges(n: int, edges: list[tuple[int, int, float]]) -> float:
    _validate_n(n)
    max_w = 1.0
    for u, v, w in edges:
        if isinstance(u, bool) or isinstance(v, bool) or not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"Edge vertex out of range [0, {n}): ({u}, {v})")
        wf = float(w)
        if not math.isfinite(wf):
            raise ValueError(f"Edge weight must be finite, got {w}")
        aw = abs(wf)
        if aw > max_w:
            max_w = aw
    return max_w


def make_directed_graph(n: int, density: float, seed: int, allow_negative: bool = False):
    """Generate a connected directed weighted graph with no negative cycles."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 2:
        raise ValueError("n must be an integer >= 2")
    rng = np.random.default_rng(seed)
    edges: list[tuple[int, int, float]] = []
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    seen: set[tuple[int, int]] = set()
    # Node potentials ensure no negative cycles even when negative weights exist
    pot = rng.uniform(0.0, 10.0, size=n) if allow_negative else np.zeros(n)

    def add_edge(u: int, v: int, base_w: float) -> None:
        w = float(base_w + pot[v] - pot[u])
        if not allow_negative and w <= 0.0:
            w = float(abs(base_w) + 0.1)
        seen.add((u, v))
        edges.append((u, v, w))
        adj[u].append((v, w))

    for i in range(n):
        add_edge(i, (i + 1) % n, float(rng.uniform(0.5, 5.0)))

    target_m = min(n * (n - 1), max(n, int(round(density * n * (n - 1)))))
    while len(edges) < target_m:
        u = int(rng.integers(0, n))
        v = int(rng.integers(0, n))
        if u != v and (u, v) not in seen:
            add_edge(u, v, float(rng.uniform(0.5, 12.0)))
    return edges, adj


def floyd_warshall_py(n: int, edges: list[tuple[int, int, float]]) -> np.ndarray:
    """Pure-Python Floyd-Warshall APSP (fair same-tier comparison against Johnson/Dijkstra/BF)."""
    max_w = _validate_edges(n, edges)
    if n == 0:
        return np.empty((0, 0), dtype=np.float64)
    eps = 1e-12 * max_w
    inf = math.inf
    dist = [[inf] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0.0
    for u, v, w in edges:
        wf = float(w)
        if wf < dist[u][v]:
            dist[u][v] = wf
    for k in range(n):
        dk = dist[k]
        for i in range(n):
            di = dist[i]
            dik = di[k]
            if dik == inf:
                continue
            for j in range(n):
                nd = dik + dk[j]
                if nd < di[j]:
                    di[j] = nd
    for i in range(n):
        if dist[i][i] < -eps:
            raise ValueError("Negative-weight cycle detected")
    return np.array(dist, dtype=np.float64)


def floyd_warshall(n: int, edges: list[tuple[int, int, float]]) -> np.ndarray:
    """Vectorized NumPy Floyd-Warshall APSP."""
    max_w = _validate_edges(n, edges)
    if n == 0:
        return np.empty((0, 0), dtype=np.float64)
    eps = 1e-12 * max_w
    dist = np.full((n, n), np.inf, dtype=np.float64)
    np.fill_diagonal(dist, 0.0)
    for u, v, w in edges:
        wf = float(w)
        if wf < dist[u, v]:
            dist[u, v] = wf
    for k in range(n):
        cand = dist[:, k : k + 1] + dist[k : k + 1, :]
        np.minimum(dist, cand, out=dist)
    if np.any(np.diag(dist) < -eps):
        raise ValueError("Negative-weight cycle detected")
    return dist


def _dijkstra_from(n: int, adj: list[list[tuple[int, float]]], src: int) -> list[float]:
    dist = [math.inf] * n
    dist[src] = 0.0
    pq: list[tuple[float, int]] = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


def repeated_dijkstra(n: int, adj: list[list[tuple[int, float]]], check_negative: bool = True) -> np.ndarray:
    """Repeated binary-heap Dijkstra APSP (non-negative weights only)."""
    _validate_n(n)
    if n == 0:
        return np.empty((0, 0), dtype=np.float64)
    if check_negative:
        for u in range(n):
            for v, w in adj[u]:
                if w < 0.0:
                    raise ValueError("Dijkstra requires non-negative edge weights")
    out = np.empty((n, n), dtype=np.float64)
    for s in range(n):
        out[s] = _dijkstra_from(n, adj, s)
    return out


def johnson_apsp(n: int, edges: list[tuple[int, int, float]], adj: list[list[tuple[int, float]]] | None = None) -> np.ndarray:
    """Johnson's APSP: Bellman-Ford potential reweighting + repeated binary-heap Dijkstra."""
    max_w = _validate_edges(n, edges)
    if n == 0:
        return np.empty((0, 0), dtype=np.float64)
    eps = 1e-12 * max_w
    h = [0.0] * n
    for _ in range(n):
        updated = False
        for u, v, w in edges:
            nh = h[u] + w
            if nh < h[v] - eps:
                h[v] = nh
                updated = True
        if not updated:
            break
    # Unified negative-cycle detection & non-negative reweighting invariant
    for u, v, w in edges:
        if h[u] + w < h[v] - eps:
            raise ValueError("Negative-weight cycle detected")

    reweighted: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        rw = w + h[u] - h[v]
        if rw < -eps:
            raise ValueError("Negative-weight cycle detected")
        if rw < 0.0:
            rw = 0.0
        reweighted[u].append((v, rw))

    out = np.empty((n, n), dtype=np.float64)
    for s in range(n):
        ds = _dijkstra_from(n, reweighted, s)
        hs = h[s]
        out[s] = [math.inf if ds[t] == math.inf else ds[t] - hs + h[t] for t in range(n)]
    return out


def repeated_bellman_ford(n: int, edges: list[tuple[int, int, float]]) -> np.ndarray:
    """Repeated Bellman-Ford APSP with early termination."""
    max_w = _validate_edges(n, edges)
    if n == 0:
        return np.empty((0, 0), dtype=np.float64)
    eps = 1e-12 * max_w
    out = np.full((n, n), np.inf, dtype=np.float64)
    for s in range(n):
        dist = [math.inf] * n
        dist[s] = 0.0
        for _ in range(n - 1):
            updated = False
            for u, v, w in edges:
                du = dist[u]
                if du != math.inf and du + w < dist[v] - eps:
                    dist[v] = du + w
                    updated = True
            if not updated:
                break
        for u, v, w in edges:
            if dist[u] != math.inf and dist[u] + w < dist[v] - eps:
                raise ValueError("Negative-weight cycle detected")
        out[s] = dist
    return out

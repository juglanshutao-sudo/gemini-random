"""DAG Topological Ordering (Kahn, Iterative 3-Color DFS, graphlib) & PERT/CPM."""
from __future__ import annotations

from collections import deque
from graphlib import CycleError, TopologicalSorter
import math
from typing import Dict, List, Optional, Sequence, Tuple


def _validate_graph(n: int, adj: Sequence[Sequence[int]]) -> None:
    if n < 0 or len(adj) != n:
        raise ValueError(f"Invalid graph: n={n}, len(adj)={len(adj)}")
    for u, nbrs in enumerate(adj):
        for v in nbrs:
            if not (0 <= v < n):
                raise ValueError(f"Vertex index out of bounds: edge ({u} -> {v}) for n={n}")


def kahn_toposort(n: int, adj: Sequence[Sequence[int]]) -> Optional[List[int]]:
    _validate_graph(n, adj)
    indeg = [0] * n
    for u in range(n):
        for v in adj[u]:
            indeg[v] += 1
    q = deque(u for u in range(n) if indeg[u] == 0)
    order: List[int] = []
    while q:
        u = q.popleft()
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    return order if len(order) == n else None


def dfs_toposort(n: int, adj: Sequence[Sequence[int]]) -> Optional[List[int]]:
    _validate_graph(n, adj)
    color = [0] * n  # 0=unvisited, 1=visiting, 2=done
    post: List[int] = []
    for start in range(n):
        if color[start] != 0:
            continue
        stack: List[Tuple[int, int]] = [(start, 0)]
        color[start] = 1
        while stack:
            u, idx = stack[-1]
            nbrs = adj[u]
            if idx < len(nbrs):
                stack[-1] = (u, idx + 1)
                v = nbrs[idx]
                if color[v] == 1:
                    return None
                if color[v] == 0:
                    color[v] = 1
                    stack.append((v, 0))
            else:
                color[u] = 2
                post.append(u)
                stack.pop()
    post.reverse()
    return post


def graphlib_toposort(n: int, adj: Sequence[Sequence[int]]) -> Optional[List[int]]:
    _validate_graph(n, adj)
    # graphlib expects node -> predecessors; build predecessors from adj
    preds: Dict[int, List[int]] = {u: [] for u in range(n)}
    for u in range(n):
        for v in adj[u]:
            preds[v].append(u)
    ts = TopologicalSorter(preds)
    try:
        return list(ts.static_order())
    except CycleError:
        return None


def pert_critical_path_from_order(
    n: int, adj: Sequence[Sequence[int]], durations: Sequence[float], order: Sequence[int]
) -> Dict[str, object]:
    """Forward/backward PERT critical-path passes given a precomputed topological order."""
    if len(durations) != n:
        raise ValueError("durations length must equal n")
    for d in durations:
        if not math.isfinite(d) or d < 0.0:
            raise ValueError(f"Task duration must be finite and >= 0, got {d}")
    es = [0.0] * n
    ef = [0.0] * n
    for u in order:
        ef[u] = es[u] + durations[u]
        for v in adj[u]:
            if ef[u] > es[v]:
                es[v] = ef[u]
    makespan = max(ef) if n > 0 else 0.0
    lf = [makespan] * n
    ls = [0.0] * n
    for u in reversed(order):
        for v in adj[u]:
            if ls[v] < lf[u]:
                lf[u] = ls[v]
        ls[u] = lf[u] - durations[u]
    slack = [ls[u] - es[u] for u in range(n)]
    tol = max(1e-12, 1e-9 * max(1.0, abs(makespan)))
    critical = [u for u in order if abs(slack[u]) <= tol]
    return {"order": list(order), "makespan": makespan, "slack": slack, "critical_nodes": critical}


def pert_critical_path(
    n: int, adj: Sequence[Sequence[int]], durations: Sequence[float]
) -> Optional[Dict[str, object]]:
    order = kahn_toposort(n, adj)
    if order is None:
        return None
    return pert_critical_path_from_order(n, adj, durations, order)


def is_valid_topological_order(n: int, adj: Sequence[Sequence[int]], order: Optional[Sequence[int]]) -> bool:
    _validate_graph(n, adj)
    if order is None or len(order) != n:
        return False
    pos = {u: i for i, u in enumerate(order)}
    if len(pos) != n:
        return False
    for u in range(n):
        for v in adj[u]:
            if pos[u] >= pos[v]:
                return False
    return True

"""DAG Algorithms: Kahn Indegree Queue, Iterative 3-Color DFS Topological Sort, and PERT/CPM Critical Path."""
from __future__ import annotations
from collections import deque
from typing import Dict, List, Optional, Tuple


def kahn_toposort(n: int, adj: List[List[int]]) -> Optional[List[int]]:
    """O(V + E) Kahn's algorithm using FIFO deque; returns None if a cycle exists."""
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


def dfs_toposort(n: int, adj: List[List[int]]) -> Optional[List[int]]:
    """O(V + E) Iterative 3-color DFS postorder topological sort; returns None on back-edge cycle."""
    # 0 = unvisited, 1 = visiting (on stack), 2 = visited
    color = [0] * n
    post: List[int] = []
    for start in range(n):
        if color[start] != 0:
            continue
        color[start] = 1
        stack = [(start, 0)]
        while stack:
            u, idx = stack[-1]
            nbrs = adj[u]
            if idx < len(nbrs):
                stack[-1] = (u, idx + 1)
                v = nbrs[idx]
                c = color[v]
                if c == 1:
                    return None
                if c == 0:
                    color[v] = 1
                    stack.append((v, 0))
            else:
                color[u] = 2
                post.append(u)
                stack.pop()
    post.reverse()
    return post


def pert_critical_path(
    n: int, adj: List[List[int]], durations: List[float]
) -> Optional[Dict[str, object]]:
    """O(V + E) PERT/CPM Forward/Backward pass computing makespan, earliest/latest start, slack & critical nodes."""
    order = kahn_toposort(n, adj)
    if order is None:
        return None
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
        if adj[u]:
            lf[u] = min(ls[v] for v in adj[u])
        ls[u] = lf[u] - durations[u]
    slack = [ls[u] - es[u] for u in range(n)]
    critical = [u for u in order if abs(slack[u]) <= 1e-9]
    return {"makespan": makespan, "es": es, "ls": ls, "slack": slack, "critical_nodes": critical}


def is_valid_topological_order(n: int, adj: List[List[int]], order: List[int]) -> bool:
    if len(order) != n or len(set(order)) != n:
        return False
    pos = [0] * n
    for idx, u in enumerate(order):
        pos[u] = idx
    for u in range(n):
        for v in adj[u]:
            if pos[u] >= pos[v]:
                return False
    return True

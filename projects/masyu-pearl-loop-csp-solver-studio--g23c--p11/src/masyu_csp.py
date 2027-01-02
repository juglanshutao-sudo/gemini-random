"""Masyu Pearl-Loop CSP Solver & Strict Validator V2 (bounds/pearl-kind checks + subtour pruning)."""
from collections import defaultdict, deque

def validate_masyu(n: int, pearls: dict[tuple[int, int], str], edges: set[tuple[tuple[int, int], tuple[int, int]]]) -> tuple[bool, str]:
    if n < 2:
        return False, "Grid size must be >= 2"
    for (r, c), kind in pearls.items():
        if not (0 <= r < n and 0 <= c < n):
            return False, f"Pearl out of bounds at {(r, c)}"
        if kind not in ("W", "B"):
            return False, f"Invalid pearl type '{kind}' at {(r, c)}"
    if not edges:
        return False, "Empty loop"
    adj = defaultdict(list)
    for u, v in edges:
        for pt in (u, v):
            if not (0 <= pt[0] < n and 0 <= pt[1] < n):
                return False, f"Edge endpoint out of bounds: {pt}"
        if abs(u[0] - v[0]) + abs(u[1] - v[1]) != 1:
            return False, f"Non-orthogonal edge {u}-{v}"
        adj[u].append(v); adj[v].append(u)
    for node, nbrs in adj.items():
        if len(nbrs) != 2:
            return False, f"Vertex {node} has degree {len(nbrs)} != 2"
    start = next(iter(adj))
    vis = {start}; q = deque([start])
    while q:
        cur = q.popleft()
        for nb in adj[cur]:
            if nb not in vis:
                vis.add(nb); q.append(nb)
    if len(vis) != len(adj):
        return False, "Multiple disjoint loops"
    def is_turn(node):
        a, b = adj[node]
        return not (a[0] == b[0] or a[1] == b[1])
    for cell, kind in pearls.items():
        if cell not in adj:
            return False, f"Pearl {cell} not visited"
        a, b = adj[cell]
        if kind == "W":
            if is_turn(cell):
                return False, f"White pearl {cell} must be straight"
            if not (is_turn(a) or is_turn(b)):
                return False, f"White pearl {cell} needs turn at adjacent cell"
        elif kind == "B":
            if not is_turn(cell):
                return False, f"Black pearl {cell} must turn"
            if is_turn(a) or is_turn(b):
                return False, f"Black pearl {cell} arms must go straight at least 2 cells"
    return True, "Valid Masyu loop"

def solve_masyu(n: int, pearls: dict[tuple[int, int], str], max_solutions: int = 2) -> list[set]:
    if n < 2:
        raise ValueError("Grid size must be >= 2")
    for (r, c), kind in pearls.items():
        if not (0 <= r < n and 0 <= c < n) or kind not in ("W", "B"):
            raise ValueError(f"Invalid pearl {(r, c)}: {kind}")
    all_edges = []
    for r in range(n):
        for c in range(n):
            if c + 1 < n: all_edges.append(((r, c), (r, c + 1)))
            if r + 1 < n: all_edges.append(((r, c), (r + 1, c)))
    rem_inc = defaultdict(int)
    for u, v in all_edges:
        rem_inc[u] += 1; rem_inc[v] += 1
    deg = defaultdict(int)
    chosen = set()
    solutions = []

    def has_premature_closed_loop(u, v):
        # Check if adding edge (u, v) closes a cycle that misses any pearl
        adj = defaultdict(list)
        for a, b in chosen:
            adj[a].append(b); adj[b].append(a)
        vis = {u}; q = deque([u])
        while q:
            cur = q.popleft()
            for nb in adj[cur]:
                if nb not in vis:
                    vis.add(nb); q.append(nb)
        if all(len(adj[x]) == 2 for x in vis):
            return any(p not in vis for p in pearls)
        return False

    def bt(idx: int):
        if len(solutions) >= max_solutions:
            return
        if idx == len(all_edges):
            ok, _ = validate_masyu(n, pearls, chosen)
            if ok:
                solutions.append(set(chosen))
            return
        u, v = all_edges[idx]
        rem_inc[u] -= 1; rem_inc[v] -= 1
        # Try including edge
        if deg[u] < 2 and deg[v] < 2:
            chosen.add((u, v)); deg[u] += 1; deg[v] += 1
            if not ((deg[u] == 1 and rem_inc[u] == 0) or (deg[v] == 1 and rem_inc[v] == 0)):
                if not has_premature_closed_loop(u, v):
                    bt(idx + 1)
            chosen.remove((u, v)); deg[u] -= 1; deg[v] -= 1
        # Try skipping edge
        ok_u = (deg[u] in (0, 2) or rem_inc[u] >= 1) and not (u in pearls and deg[u] + rem_inc[u] < 2)
        ok_v = (deg[v] in (0, 2) or rem_inc[v] >= 1) and not (v in pearls and deg[v] + rem_inc[v] < 2)
        if ok_u and ok_v:
            bt(idx + 1)
        rem_inc[u] += 1; rem_inc[v] += 1

    bt(0)
    return solutions

PRESETS = {
    "4x4_intro": (4, {(0, 0): "B", (0, 3): "B", (3, 0): "B", (3, 3): "B", (0, 1): "W", (2, 3): "W"}),
    "4x4_corner_mix": (4, {(0, 0): "B", (2, 2): "B", (0, 1): "W", (3, 1): "W"}),
}

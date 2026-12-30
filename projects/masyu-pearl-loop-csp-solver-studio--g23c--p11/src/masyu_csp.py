"""Masyu Pearl-Loop CSP Solver & Single-Loop Validator."""
from collections import deque

# Edge represented as canonical tuple ((r1, c1), (r2, c2)) with (r1, c1) < (r2, c2)
def _canon(a, b):
    return (a, b) if a < b else (b, a)

def validate_masyu(n: int, pearls: dict[tuple[int, int], str], edges: set[tuple[tuple[int, int], tuple[int, int]]]) -> tuple[bool, str]:
    if not edges:
        return False, "Empty loop"
    adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for a, b in edges:
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) != 1:
            return False, "Non-orthogonal edge"
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    for cell, nbrs in adj.items():
        if len(nbrs) != 2:
            return False, f"Cell {cell} degree != 2"
    # Single connected loop check
    start = next(iter(adj))
    seen = {start}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                q.append(v)
    if len(seen) != len(adj):
        return False, "Multiple disjoint loops"

    def is_straight(cell):
        (r1, c1), (r2, c2) = adj[cell]
        return (r1 == r2) or (c1 == c2)

    for cell, kind in pearls.items():
        if cell not in adj:
            return False, f"Pearl {cell} not visited"
        n1, n2 = adj[cell]
        if kind == "W":
            if not is_straight(cell):
                return False, f"White pearl {cell} must go straight"
            if is_straight(n1) and is_straight(n2):
                return False, f"White pearl {cell} must turn at an adjacent cell"
        elif kind == "B":
            if is_straight(cell):
                return False, f"Black pearl {cell} must turn 90 degrees"
            if not (is_straight(n1) and is_straight(n2)):
                return False, f"Black pearl {cell} must go straight for >=2 cells on both arms"
    return True, "Valid Masyu loop"

def solve_masyu(n: int, pearls: dict[tuple[int, int], str], max_solutions: int = 2) -> list[set]:
    """Backtracking CSP solver over grid edges with degree<=2, pearl-rule pruning, and single-loop check."""
    all_edges = []
    for r in range(n):
        for c in range(n):
            if c + 1 < n:
                all_edges.append(((r, c), (r, c + 1)))
            if r + 1 < n:
                all_edges.append(((r, c), (r + 1, c)))

    deg = {(r, c): 0 for r in range(n) for c in range(n)}
    rem_inc = {(r, c): 0 for r in range(n) for c in range(n)}
    for a, b in all_edges:
        rem_inc[a] += 1; rem_inc[b] += 1

    chosen: set = set()
    solutions: list[set] = []

    def backtrack(idx: int):
        if len(solutions) >= max_solutions:
            return
        if idx == len(all_edges):
            if all(deg[cell] in (0, 2) for cell in deg):
                ok, _ = validate_masyu(n, pearls, chosen)
                if ok:
                    solutions.append(set(chosen))
            return
        a, b = all_edges[idx]
        rem_inc[a] -= 1; rem_inc[b] -= 1
        # Branch 1: include edge (if degrees allow)
        if deg[a] < 2 and deg[b] < 2:
            chosen.add((a, b))
            deg[a] += 1; deg[b] += 1
            if not ((rem_inc[a] == 0 and deg[a] == 1) or (rem_inc[b] == 0 and deg[b] == 1)):
                backtrack(idx + 1)
            deg[a] -= 1; deg[b] -= 1
            chosen.remove((a, b))
        # Branch 2: exclude edge (prune if pearl left unreachable or odd degree forced)
        bad_a = (deg[a] == 1 and rem_inc[a] == 0) or (a in pearls and deg[a] + rem_inc[a] < 2)
        bad_b = (deg[b] == 1 and rem_inc[b] == 0) or (b in pearls and deg[b] + rem_inc[b] < 2)
        if not (bad_a or bad_b):
            backtrack(idx + 1)
        rem_inc[a] += 1; rem_inc[b] += 1

    backtrack(0)
    return solutions

PRESETS = {
    "4x4_intro": {
        "n": 4,
        "pearls": {(0, 0): "B", (0, 2): "W", (3, 3): "B", (2, 0): "W"},
    }
}

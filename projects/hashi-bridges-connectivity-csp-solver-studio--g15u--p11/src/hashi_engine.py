"""Hashiwokakero (Bridges) rule validator, CSP backtracking solver, and hint generator."""

from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Island:
    id: int
    r: int
    c: int
    target: int


def build_candidate_edges(islands: List[Island]) -> List[Tuple[int, int]]:
    """Find all valid orthogonal line-of-sight island pairs (u < v)."""
    pos_map = {(isl.r, isl.c): isl.id for isl in islands}
    max_r = max((isl.r for isl in islands), default=0)
    max_c = max((isl.c for isl in islands), default=0)
    edges = set()
    for isl in islands:
        for dr, dc in [(0, 1), (1, 0)]:
            r, c = isl.r + dr, isl.c + dc
            while 0 <= r <= max_r and 0 <= c <= max_c:
                if (r, c) in pos_map:
                    u, v = isl.id, pos_map[(r, c)]
                    edges.add((min(u, v), max(u, v)))
                    break
                r += dr
                c += dc
    return sorted(edges)


def edges_cross(islands: List[Island], e1: Tuple[int, int], e2: Tuple[int, int]) -> bool:
    a, b = islands[e1[0]], islands[e1[1]]
    c, d = islands[e2[0]], islands[e2[1]]
    if len({e1[0], e1[1], e2[0], e2[1]}) < 4:
        return False
    h1 = a.r == b.r
    h2 = c.r == d.r
    if h1 == h2:
        return False
    horiz = (a, b) if h1 else (c, d)
    vert = (c, d) if h1 else (a, b)
    hr = horiz[0].r
    hc1, hc2 = min(horiz[0].c, horiz[1].c), max(horiz[0].c, horiz[1].c)
    vc = vert[0].c
    vr1, vr2 = min(vert[0].r, vert[1].r), max(vert[0].r, vert[1].r)
    return (hc1 < vc < hc2) and (vr1 < hr < vr2)


def validate_hashi(islands: List[Island], bridges: Dict[Tuple[int, int], int]) -> Tuple[bool, List[str]]:
    """Validate complete Nikoli Hashiwokakero rules: counts, max-2, non-crossing, single component."""
    errors: List[str] = []
    valid_pairs = set(build_candidate_edges(islands))
    deg = [0] * len(islands)
    active_edges: List[Tuple[int, int]] = []

    for (u, v), cnt in bridges.items():
        if cnt == 0:
            continue
        pair = (min(u, v), max(u, v))
        if pair not in valid_pairs:
            errors.append(f"Invalid bridge pair {pair}")
            continue
        if cnt not in (1, 2):
            errors.append(f"Bridge count on {pair} must be 0, 1, or 2 (got {cnt})")
            continue
        deg[pair[0]] += cnt
        deg[pair[1]] += cnt
        active_edges.append(pair)

    for isl in islands:
        if deg[isl.id] != isl.target:
            errors.append(f"Island {isl.id} at ({isl.r},{isl.c}) has {deg[isl.id]} bridges, needs {isl.target}")

    for i in range(len(active_edges)):
        for j in range(i + 1, len(active_edges)):
            if edges_cross(islands, active_edges[i], active_edges[j]):
                errors.append(f"Crossing bridges: {active_edges[i]} and {active_edges[j]}")

    # Single connected component check
    if islands:
        adj: List[List[int]] = [[] for _ in range(len(islands))]
        for u, v in active_edges:
            adj[u].append(v)
            adj[v].append(u)
        vis = {0}
        q = deque([0])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in vis:
                    vis.add(v)
                    q.append(v)
        if len(vis) != len(islands):
            errors.append(f"Graph disconnected: reached {len(vis)}/{len(islands)} islands")

    return len(errors) == 0, errors


def solve_hashi(islands: List[Island]) -> Optional[Dict[Tuple[int, int], int]]:
    """Backtracking CSP solver with crossing pruning and remaining-capacity bounds."""
    edges = build_candidate_edges(islands)
    n = len(islands)
    m = len(edges)
    crosses = [[] for _ in range(m)]
    for i in range(m):
        for j in range(i + 1, m):
            if edges_cross(islands, edges[i], edges[j]):
                crosses[i].append(j)
                crosses[j].append(i)

    inc = [[] for _ in range(n)]
    for idx, (u, v) in enumerate(edges):
        inc[u].append(idx)
        inc[v].append(idx)

    val = [-1] * m
    deg = [0] * n

    def feasible() -> bool:
        for i in range(n):
            rem_cap = sum(2 for e_idx in inc[i] if val[e_idx] == -1)
            if deg[i] > islands[i].target or deg[i] + rem_cap < islands[i].target:
                return False
        return True

    def backtrack(pos: int) -> bool:
        if pos == m:
            sol = {edges[i]: val[i] for i in range(m) if val[i] > 0}
            ok, _ = validate_hashi(islands, sol)
            return ok

        u, v = edges[pos]
        has_cross = any(val[c] > 0 for c in crosses[pos])
        choices = [0] if has_cross else [2, 1, 0]
        for ch in choices:
            if deg[u] + ch > islands[u].target or deg[v] + ch > islands[v].target:
                continue
            val[pos] = ch
            deg[u] += ch
            deg[v] += ch
            if feasible() and backtrack(pos + 1):
                return True
            deg[u] -= ch
            deg[v] -= ch
            val[pos] = -1
        return False

    if backtrack(0):
        return {edges[i]: val[i] for i in range(m) if val[i] > 0}
    return None


PUZZLES = {
    "5x5_classic": [
        Island(0, 0, 0, 3), Island(1, 0, 2, 4), Island(2, 0, 4, 2),
        Island(3, 2, 0, 2), Island(4, 2, 2, 3), Island(5, 2, 4, 2),
        Island(6, 4, 0, 1), Island(7, 4, 2, 3), Island(8, 4, 4, 2),
    ],
    "5x5_cross_trap": [
        Island(0, 0, 0, 2), Island(1, 0, 4, 3),
        Island(2, 2, 0, 3), Island(3, 2, 2, 2), Island(4, 2, 4, 3),
        Island(5, 4, 0, 2), Island(6, 4, 2, 1), Island(7, 4, 4, 2),
    ],
}

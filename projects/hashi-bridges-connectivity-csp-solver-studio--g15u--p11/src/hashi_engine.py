"""Hashiwokakero (Bridges) CSP Solver & Validator V2 (ID-mapped, crossing validation)."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Island:
    id: int
    r: int
    c: int
    target: int


def build_candidate_edges(islands: List[Island]) -> List[Tuple[int, int]]:
    edges = []
    by_r: Dict[int, List[Island]] = {}
    by_c: Dict[int, List[Island]] = {}
    for isl in islands:
        by_r.setdefault(isl.r, []).append(isl)
        by_c.setdefault(isl.c, []).append(isl)
    for row_list in by_r.values():
        row_list.sort(key=lambda x: x.c)
        for a, b in zip(row_list, row_list[1:]):
            edges.append((min(a.id, b.id), max(a.id, b.id)))
    for col_list in by_c.values():
        col_list.sort(key=lambda x: x.r)
        for a, b in zip(col_list, col_list[1:]):
            edges.append((min(a.id, b.id), max(a.id, b.id)))
    return sorted(set(edges))


def edges_cross(islands: List[Island], e1: Tuple[int, int], e2: Tuple[int, int]) -> bool:
    by_id = {isl.id: isl for isl in islands}
    a, b = by_id[e1[0]], by_id[e1[1]]
    c, d = by_id[e2[0]], by_id[e2[1]]
    if a.r == b.r and c.c == d.c:
        return min(a.c, b.c) < c.c < max(a.c, b.c) and min(c.r, d.r) < a.r < max(c.r, d.r)
    if a.c == b.c and c.r == d.r:
        return min(c.c, d.c) < a.c < max(c.c, d.c) and min(a.r, b.r) < c.r < max(a.r, b.r)
    return False


def validate_hashi(islands: List[Island], bridges: Dict[Tuple[int, int], int]) -> Tuple[bool, str]:
    ids = {isl.id for isl in islands}
    deg = {isl.id: 0 for isl in islands}
    active = []
    for (u, v), cnt in bridges.items():
        if cnt < 0 or cnt > 2:
            return False, f"Invalid bridge count {cnt} on edge {(u, v)}"
        if cnt > 0:
            if u not in ids or v not in ids:
                return False, f"Unknown island in edge {(u, v)}"
            deg[u] += cnt
            deg[v] += cnt
            active.append((u, v))
    for isl in islands:
        if deg[isl.id] != isl.target:
            return False, f"Island {isl.id} has {deg[isl.id]} bridges, expected {isl.target}"
    for i in range(len(active)):
        for j in range(i + 1, len(active)):
            if edges_cross(islands, active[i], active[j]):
                return False, f"Bridges {active[i]} and {active[j]} cross!"
    adj: Dict[int, List[int]] = {isl.id: [] for isl in islands}
    for u, v in active:
        adj[u].append(v)
        adj[v].append(u)
    seen = {islands[0].id}
    stack = [islands[0].id]
    while stack:
        u = stack.pop()
        for w in adj[u]:
            if w not in seen:
                seen.add(w)
                stack.append(w)
    if len(seen) != len(islands):
        return False, f"Disconnected graph: reached {len(seen)}/{len(islands)} islands"
    return True, "OK"


def solve_hashi(islands: List[Island]) -> Optional[Dict[Tuple[int, int], int]]:
    edges = build_candidate_edges(islands)
    m = len(edges)
    cross_with = [set() for _ in range(m)]
    for i in range(m):
        for j in range(i + 1, m):
            if edges_cross(islands, edges[i], edges[j]):
                cross_with[i].add(j)
                cross_with[j].add(i)

    id_to_idx = {isl.id: idx for idx, isl in enumerate(islands)}
    n = len(islands)
    deg = [0] * n
    rem_edges = [0] * n
    for u, v in edges:
        rem_edges[id_to_idx[u]] += 1
        rem_edges[id_to_idx[v]] += 1
    chosen = [0] * m

    def backtrack(pos: int) -> bool:
        if pos == m:
            if any(deg[i] != islands[i].target for i in range(n)):
                return False
            br = {edges[k]: chosen[k] for k in range(m) if chosen[k] > 0}
            ok, _ = validate_hashi(islands, br)
            return ok

        u_id, v_id = edges[pos]
        u, v = id_to_idx[u_id], id_to_idx[v_id]
        rem_edges[u] -= 1
        rem_edges[v] -= 1
        blocked = any(chosen[j] > 0 for j in cross_with[pos] if j < pos)
        max_k = 0 if blocked else min(2, islands[u].target - deg[u], islands[v].target - deg[v])

        for k in range(max_k, -1, -1):
            if deg[u] + k + 2 * rem_edges[u] < islands[u].target:
                continue
            if deg[v] + k + 2 * rem_edges[v] < islands[v].target:
                continue
            chosen[pos] = k
            deg[u] += k
            deg[v] += k
            if backtrack(pos + 1):
                return True
            deg[u] -= k
            deg[v] -= k
        chosen[pos] = 0
        rem_edges[u] += 1
        rem_edges[v] += 1
        return False

    if backtrack(0):
        return {edges[k]: chosen[k] for k in range(m) if chosen[k] > 0}
    return None

from typing import Dict, List, Optional, Set, Tuple


def norm_edge(u: Tuple[int, int], v: Tuple[int, int]):
    return (u, v) if u < v else (v, u)


def all_grid_edges(rows: int, cols: int) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    edges = []
    for r in range(rows + 1):
        for c in range(cols):
            edges.append(((r, c), (r, c + 1)))
    for r in range(rows):
        for c in range(cols + 1):
            edges.append(((r, c), (r + 1, c)))
    return edges


def verify_solution(rows: int, cols: int, clues: Dict[Tuple[int, int], Tuple[str, int]], edges: Set[Tuple[Tuple[int, int], Tuple[int, int]]]) -> bool:
    if rows < 1 or cols < 1 or not edges:
        return False
    valid_edges = set(all_grid_edges(rows, cols))
    norm_edges: Set[Tuple[Tuple[int, int], Tuple[int, int]]] = set()
    adj: Dict[Tuple[int, int], List[Tuple[int, int]]] = {}
    for e in edges:
        ne = norm_edge(e[0], e[1])
        if ne not in valid_edges or ne in norm_edges:
            return False
        norm_edges.add(ne)
        adj.setdefault(ne[0], []).append(ne[1])
        adj.setdefault(ne[1], []).append(ne[0])

    if any(len(nbs) != 2 for nbs in adj.values()):
        return False
    start = next(iter(adj))
    seen = {start}
    stack = [start]
    while stack:
        cur = stack.pop()
        for nb in adj[cur]:
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    if len(seen) != len(adj):
        return False

    def straight_len(v, d):
        dr, dc = d
        cur = v
        cnt = 0
        while True:
            nxt = (cur[0] + dr, cur[1] + dc)
            if norm_edge(cur, nxt) in norm_edges:
                cnt += 1
                cur = nxt
            else:
                break
        return cnt

    for v, (color, target) in clues.items():
        if color not in ("W", "B") or target < 2 or v not in adj:
            return False
        n1, n2 = adj[v]
        d1 = (n1[0] - v[0], n1[1] - v[1])
        d2 = (n2[0] - v[0], n2[1] - v[1])
        is_straight = (d1[0] + d2[0] == 0) and (d1[1] + d2[1] == 0)
        if color == "W" and not is_straight:
            return False
        if color == "B" and is_straight:
            return False
        if straight_len(v, d1) + straight_len(v, d2) != target:
            return False
    return True


def solve_shingoki(rows: int, cols: int, clues: Dict[Tuple[int, int], Tuple[str, int]]) -> Optional[Set[Tuple[Tuple[int, int], Tuple[int, int]]]]:
    if rows < 1 or cols < 1:
        raise ValueError("rows and cols must be >= 1")
    for v, (col, val) in clues.items():
        if col not in ("W", "B") or val < 2 or not (0 <= v[0] <= rows and 0 <= v[1] <= cols):
            raise ValueError(f"Invalid clue at {v}: {(col, val)}")
    edges_list = all_grid_edges(rows, cols)
    deg: Dict[Tuple[int, int], int] = {}
    rem_deg: Dict[Tuple[int, int], int] = {}
    for u, v in edges_list:
        rem_deg[u] = rem_deg.get(u, 0) + 1
        rem_deg[v] = rem_deg.get(v, 0) + 1
    chosen: Set[Tuple[Tuple[int, int], Tuple[int, int]]] = set()

    def backtrack(idx: int) -> bool:
        if idx == len(edges_list):
            return verify_solution(rows, cols, clues, chosen)
        e = edges_list[idx]
        u, v = e
        rem_deg[u] -= 1
        rem_deg[v] -= 1
        du, dv = deg.get(u, 0), deg.get(v, 0)
        if du < 2 and dv < 2:
            deg[u] = du + 1
            deg[v] = dv + 1
            chosen.add(e)
            ok = True
            for w in (u, v):
                if deg[w] == 1 and rem_deg[w] == 0:
                    ok = False
                if w in clues and deg[w] + rem_deg[w] < 2:
                    ok = False
            if ok and backtrack(idx + 1):
                return True
            chosen.remove(e)
            deg[u] = du
            deg[v] = dv
        ok = True
        for w in (u, v):
            dw = deg.get(w, 0)
            if dw == 1 and rem_deg[w] == 0:
                ok = False
            if w in clues and dw + rem_deg[w] < 2:
                ok = False
        if ok and backtrack(idx + 1):
            return True
        rem_deg[u] += 1
        rem_deg[v] += 1
        return False

    return set(chosen) if backtrack(0) else None


SAMPLE_PUZZLE = (3, 3, {(0, 1): ("W", 3), (0, 3): ("B", 5), (2, 2): ("B", 2), (3, 0): ("B", 5)})

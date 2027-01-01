"""Knight's Tour solver using Warnsdorff's rule + Pohl lookahead tie-breaking + closed-tour pruning."""

from __future__ import annotations

from typing import List, Optional, Tuple

MOVES = ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1))


def is_knight_move(a: Tuple[int, int], b: Tuple[int, int]) -> bool:
    dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
    return (dr == 1 and dc == 2) or (dr == 2 and dc == 1)


def verify_tour(n: int, tour: List[Tuple[int, int]], closed: bool = False) -> bool:
    if len(tour) != n * n or len(set(tour)) != n * n:
        return False
    for r, c in tour:
        if not (0 <= r < n and 0 <= c < n):
            return False
    for i in range(len(tour) - 1):
        if not is_knight_move(tour[i], tour[i + 1]):
            return False
    if closed and not is_knight_move(tour[-1], tour[0]):
        return False
    return True


def _try_solve(n: int, start: Tuple[int, int], closed: bool, max_nodes: int, mode: int) -> Optional[List[Tuple[int, int]]]:
    sr, sc = start
    visited = [[False] * n for _ in range(n)]
    path: List[Tuple[int, int]] = [(sr, sc)]
    visited[sr][sc] = True
    total = n * n
    mid = (n - 1) / 2.0
    nodes = 0

    def degree(r: int, c: int) -> int:
        cnt = 0
        for dr, dc in MOVES:
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and not visited[nr][nc]:
                cnt += 1
        return cnt

    def second_degree_sum(r: int, c: int) -> int:
        s = 0
        for dr, dc in MOVES:
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and not visited[nr][nc]:
                s += degree(nr, nc)
        return s

    def dfs(r: int, c: int) -> bool:
        nonlocal nodes
        step = len(path)
        if step == total:
            return (not closed) or is_knight_move((r, c), (sr, sc))
        nodes += 1
        if nodes > max_nodes:
            return False
        if closed and step < total - 1 and degree(sr, sc) == 0:
            return False
        cands = []
        for dr, dc in MOVES:
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and not visited[nr][nc]:
                deg = degree(nr, nc)
                if deg == 0 and step + 1 < total:
                    continue
                start_pen = 1 if (closed and is_knight_move((nr, nc), (sr, sc)) and step + 1 < total) else 0
                sq_dist = -((nr - mid) ** 2 + (nc - mid) ** 2)
                if mode == 0:
                    key = (deg, sq_dist, start_pen, nr, nc)
                elif mode == 1:
                    key = (deg, start_pen, sq_dist, nr, nc)
                else:
                    key = (deg, second_degree_sum(nr, nc), sq_dist, start_pen, nr, nc)
                cands.append((key, nr, nc))
        cands.sort()
        for _, nr, nc in cands:
            visited[nr][nc] = True
            path.append((nr, nc))
            if dfs(nr, nc):
                return True
            path.pop()
            visited[nr][nc] = False
        return False

    return path if dfs(sr, sc) else None


def solve_knight_tour(n: int, start: Tuple[int, int] = (0, 0), closed: bool = False, max_nodes: int = 200000) -> Optional[List[Tuple[int, int]]]:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("Board size n must be an integer")
    if n < 5:
        raise ValueError("Board size n must be >= 5 for a Knight's Tour")
    sr, sc = start
    if not (0 <= sr < n and 0 <= sc < n):
        raise ValueError("Start square out of bounds")
    if closed and (n % 2 == 1):
        return None  # Odd x Odd boards have no closed Knight's Tour (bipartite parity)

    budget_per_mode = max(5000, max_nodes // 3)
    for mode in (0, 1, 2):
        res = _try_solve(n, start, closed, budget_per_mode, mode)
        if res is not None:
            return res
    return None

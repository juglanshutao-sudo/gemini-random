"""Akari (Light Up) CSP solver with wall-count propagation and backtracking."""
from __future__ import annotations

DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def is_valid_akari(board: list[str], bulbs: set[tuple[int, int]]) -> bool:
    h, w = len(board), len(board[0])
    lit = set(bulbs)
    for r, c in bulbs:
        if board[r][c] != ".":
            return False
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            while 0 <= nr < h and 0 <= nc < w and board[nr][nc] == ".":
                if (nr, nc) in bulbs:
                    return False
                lit.add((nr, nc))
                nr += dr
                nc += dc
    for r in range(h):
        for c in range(w):
            ch = board[r][c]
            if ch == "." and (r, c) not in lit:
                return False
            if ch in "01234":
                cnt = sum(1 for dr, dc in DIRS if (r + dr, c + dc) in bulbs)
                if cnt != int(ch):
                    return False
    return True


def solve_akari(board: list[str], max_solutions: int = 2) -> list[set[tuple[int, int]]]:
    h, w = len(board), len(board[0])
    whites = [(r, c) for r in range(h) for c in range(w) if board[r][c] == "."]
    walls = [(r, c, int(board[r][c])) for r in range(h) for c in range(w) if board[r][c] in "01234"]
    # Precompute visibility sets for each white cell
    vis: dict[tuple[int, int], set[tuple[int, int]]] = {}
    for r, c in whites:
        s = {(r, c)}
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            while 0 <= nr < h and 0 <= nc < w and board[nr][nc] == ".":
                s.add((nr, nc))
                nr += dr
                nc += dc
        vis[(r, c)] = s

    solutions: list[set[tuple[int, int]]] = []
    bulbs: set[tuple[int, int]] = set()
    banned: set[tuple[int, int]] = set()

    def wall_ok() -> bool:
        for r, c, req in walls:
            nbrs = [(r + dr, c + dc) for dr, dc in DIRS if 0 <= r + dr < h and 0 <= c + dc < w and board[r + dr][c + dc] == "."]
            cur = sum(1 for x in nbrs if x in bulbs)
            rem = sum(1 for x in nbrs if x not in bulbs and x not in banned)
            if cur > req or cur + rem < req:
                return False
        return True

    def dfs():
        if len(solutions) >= max_solutions:
            return
        if not wall_ok():
            return
        lit = set()
        for b in bulbs:
            lit.update(vis[b])
        unlit = [p for p in whites if p not in lit]
        if not unlit:
            if is_valid_akari(board, bulbs):
                solutions.append(set(bulbs))
            return
        # MRV: pick unlit cell with fewest legal bulb candidates that can light it
        best_cell = None
        best_cands = None
        for cell in unlit:
            cands = [p for p in vis[cell] if p not in banned and p not in bulbs and p not in lit]
            if not cands:
                return
            if best_cands is None or len(cands) < len(best_cands):
                best_cands = cands
                best_cell = cell
        newly_banned: list[tuple[int, int]] = []
        for cand in best_cands:
            bulbs.add(cand)
            dfs()
            bulbs.remove(cand)
            banned.add(cand)
            newly_banned.append(cand)
        for p in newly_banned:
            banned.remove(p)

    dfs()
    return solutions

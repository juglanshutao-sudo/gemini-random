"""Akari (Light Up) CSP solver with wall-neighbor unit propagation and MRV backtracking (V2)."""
from __future__ import annotations

DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))
VALID_CELLS = set(".#01234")


def _validate_board(board: list[str]) -> tuple[int, int]:
    if not board or not board[0]:
        raise ValueError("Board must be a non-empty rectangular grid")
    w = len(board[0])
    for row in board:
        if len(row) != w:
            raise ValueError("Board rows must all have equal length")
        for ch in row:
            if ch not in VALID_CELLS:
                raise ValueError(f"Invalid Akari board character: {ch!r}")
    return len(board), w


def is_valid_akari(board: list[str], bulbs: set[tuple[int, int]]) -> bool:
    h, w = _validate_board(board)
    lit = set()
    for r, c in bulbs:
        if not (0 <= r < h and 0 <= c < w) or board[r][c] != ".":
            return False
        lit.add((r, c))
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
    h, w = _validate_board(board)
    if max_solutions < 1:
        raise ValueError("max_solutions must be >= 1")
    whites = [(r, c) for r in range(h) for c in range(w) if board[r][c] == "."]
    walls = [(r, c, int(board[r][c])) for r in range(h) for c in range(w) if board[r][c] in "01234"]
    wall_nbrs = {
        (r, c): [(r + dr, c + dc) for dr, dc in DIRS if 0 <= r + dr < h and 0 <= c + dc < w and board[r + dr][c + dc] == "."]
        for r, c, _ in walls
    }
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

    def propagate(bulbs: set[tuple[int, int]], banned: set[tuple[int, int]]) -> tuple[set[tuple[int, int]], set[tuple[int, int]]] | None:
        b = set(bulbs)
        ban = set(banned)
        while True:
            changed = False
            lit = set()
            for x in b:
                lit.update(vis[x])
            for r, c, req in walls:
                nbrs = wall_nbrs[(r, c)]
                cur = sum(1 for x in nbrs if x in b)
                avail = [x for x in nbrs if x not in b and x not in ban and x not in lit]
                if cur > req or cur + len(avail) < req:
                    return None
                if cur == req:
                    for x in avail:
                        ban.add(x)
                        changed = True
                elif cur + len(avail) == req:
                    for x in avail:
                        if any(other in vis[x] for other in b):
                            return None
                        b.add(x)
                        lit.update(vis[x])
                        changed = True
            if not changed:
                return b, ban

    def dfs(bulbs: set[tuple[int, int]], banned: set[tuple[int, int]]):
        if len(solutions) >= max_solutions:
            return
        prop = propagate(bulbs, banned)
        if prop is None:
            return
        b, ban = prop
        lit = set()
        for x in b:
            lit.update(vis[x])
        unlit = [p for p in whites if p not in lit]
        if not unlit:
            if is_valid_akari(board, b):
                solutions.append(b)
            return
        best_cands = None
        for cell in unlit:
            cands = [p for p in vis[cell] if p not in ban and p not in b and p not in lit]
            if not cands:
                return
            if best_cands is None or len(cands) < len(best_cands):
                best_cands = cands
        cur_ban = set(ban)
        for cand in best_cands:
            dfs(b | {cand}, cur_ban)
            cur_ban.add(cand)

    dfs(set(), set())
    return solutions

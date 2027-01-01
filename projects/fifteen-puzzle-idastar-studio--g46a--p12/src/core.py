"""15-Puzzle Solvability Parity Verifier & Admissible Manhattan + Linear-Conflict IDA* Optimal Solver."""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

GOAL = tuple(list(range(1, 16)) + [0])
GOAL_POS = {v: (i // 4, i % 4) for i, v in enumerate(GOAL)}


def validate_board(board: Sequence[int]) -> Tuple[int, ...]:
    b = tuple(board)
    if len(b) != 16 or not all(isinstance(x, int) and not isinstance(x, bool) for x in b):
        raise ValueError("Board must be a 16-integer permutation of 0..15")
    if set(b) != set(range(16)):
        raise ValueError("Board must be a permutation of 0..15")
    return b


def inversion_count(board: Sequence[int]) -> int:
    tiles = [x for x in board if x != 0]
    inv = 0
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inv += 1
    return inv


def is_solvable(board: Sequence[int]) -> bool:
    b = validate_board(board)
    inv = inversion_count(b)
    blank_row_from_bottom = 4 - (b.index(0) // 4)
    return (inv % 2 == 0) if (blank_row_from_bottom % 2 == 1) else (inv % 2 == 1)


def _line_conflicts(tiles: List[int]) -> int:
    """Admissible Hansson-Mayer-Yung (1992) linear conflict count for one row or column."""
    n = len(tiles)
    if n < 2:
        return 0
    adj = [set() for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            if tiles[i] > tiles[j]:
                adj[i].add(j)
                adj[j].add(i)
    removed = 0
    while True:
        best = max(range(n), key=lambda k: len(adj[k]))
        if not adj[best]:
            break
        for nb in list(adj[best]):
            adj[nb].discard(best)
        adj[best].clear()
        removed += 1
    return 2 * removed


def heuristic_mlc(board: Sequence[int]) -> int:
    """Admissible Manhattan Distance + Linear Conflict heuristic."""
    dist = 0
    for i, v in enumerate(board):
        if v == 0:
            continue
        r, c = i // 4, i % 4
        gr, gc = GOAL_POS[v]
        dist += abs(r - gr) + abs(c - gc)
    for r in range(4):
        row_tiles = [board[r * 4 + c] for c in range(4) if board[r * 4 + c] != 0 and GOAL_POS[board[r * 4 + c]][0] == r]
        dist += _line_conflicts(row_tiles)
    for c in range(4):
        col_tiles = [board[r * 4 + c] for r in range(4) if board[r * 4 + c] != 0 and GOAL_POS[board[r * 4 + c]][1] == c]
        dist += _line_conflicts(col_tiles)
    return dist


def solve_idastar(board: Sequence[int], max_nodes: int = 250000) -> Optional[List[str]]:
    b = list(validate_board(board))
    if not is_solvable(b):
        return None
    if tuple(b) == GOAL:
        return []
    bound = heuristic_mlc(b)
    path: List[str] = []
    nodes = [0]
    moves = [("U", -4), ("D", 4), ("L", -1), ("R", 1)]
    opp = {"U": "D", "D": "U", "L": "R", "R": "L"}

    def dfs(g: int, z: int, last_dir: str) -> int:
        nodes[0] += 1
        if nodes[0] > max_nodes:
            return -2
        f = g + heuristic_mlc(b)
        if f > bound:
            return f
        if tuple(b) == GOAL:
            return -1
        mn = 10**9
        zr, zc = z // 4, z % 4
        for name, delta in moves:
            if name == opp.get(last_dir):
                continue
            if name == "L" and zc == 0:
                continue
            if name == "R" and zc == 3:
                continue
            if name == "U" and zr == 0:
                continue
            if name == "D" and zr == 3:
                continue
            nz = z + delta
            b[z], b[nz] = b[nz], b[z]
            path.append(name)
            t = dfs(g + 1, nz, name)
            if t == -1:
                return -1
            if t == -2:
                return -2
            if t < mn:
                mn = t
            path.pop()
            b[z], b[nz] = b[nz], b[z]
        return mn

    z0 = b.index(0)
    while bound <= 80:
        t = dfs(0, z0, "")
        if t == -1:
            return list(path)
        if t == -2 or t == 10**9:
            return None
        bound = t
    return None

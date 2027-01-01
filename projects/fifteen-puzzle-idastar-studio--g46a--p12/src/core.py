"""15-Puzzle solvability verifier + Manhattan + Linear-Conflict IDA* optimal solver."""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

GOAL = tuple(list(range(1, 16)) + [0])
GOAL_POS = {v: ((v - 1) // 4, (v - 1) % 4) for v in range(1, 16)}


def validate_board(board: Sequence[int]) -> Tuple[int, ...]:
    b = tuple(board)
    if len(b) != 16 or set(b) != set(range(16)):
        raise ValueError("Board must be a permutation of 0..15")
    return b


def is_solvable(board: Sequence[int]) -> bool:
    b = validate_board(board)
    inv = 0
    nonzero = [x for x in b if x != 0]
    for i in range(len(nonzero)):
        for j in range(i + 1, len(nonzero)):
            if nonzero[i] > nonzero[j]:
                inv += 1
    blank_row_from_bottom = 4 - (b.index(0) // 4)
    return (inv + blank_row_from_bottom) % 2 == 1


def heuristic_mlc(board: Sequence[int]) -> int:
    """Admissible Manhattan Distance + Linear Conflict heuristic."""
    dist = 0
    for idx, v in enumerate(board):
        if v == 0:
            continue
        gr, gc = GOAL_POS[v]
        dist += abs(idx // 4 - gr) + abs(idx % 4 - gc)
    # Row linear conflicts
    for r in range(4):
        row_tiles = []
        for c in range(4):
            v = board[r * 4 + c]
            if v != 0 and GOAL_POS[v][0] == r:
                row_tiles.append(GOAL_POS[v][1])
        for i in range(len(row_tiles)):
            for j in range(i + 1, len(row_tiles)):
                if row_tiles[i] > row_tiles[j]:
                    dist += 2
    # Column linear conflicts
    for c in range(4):
        col_tiles = []
        for r in range(4):
            v = board[r * 4 + c]
            if v != 0 and GOAL_POS[v][1] == c:
                col_tiles.append(GOAL_POS[v][0])
        for i in range(len(col_tiles)):
            for j in range(i + 1, len(col_tiles)):
                if col_tiles[i] > col_tiles[j]:
                    dist += 2
    return dist


def solve_idastar(board: Sequence[int], max_nodes: int = 200000) -> Optional[List[str]]:
    start = list(validate_board(board))
    if not is_solvable(start):
        return None
    if tuple(start) == GOAL:
        return []

    bound = heuristic_mlc(start)
    path: List[str] = []
    nodes = 0
    MOVES = (("U", -1, 0), ("D", 1, 0), ("L", 0, -1), ("R", 0, 1))
    OPP = {"U": "D", "D": "U", "L": "R", "R": "L"}

    def dfs(g: int, zero_idx: int, prev_move: str) -> int:
        nonlocal nodes
        h = heuristic_mlc(start)
        f = g + h
        if f > bound:
            return f
        if h == 0:
            return -1  # Found!
        nodes += 1
        if nodes > max_nodes:
            return 10**9
        zr, zc = zero_idx // 4, zero_idx % 4
        min_next = 10**9
        for name, dr, dc in MOVES:
            if prev_move and OPP[prev_move] == name:
                continue
            nr, nc = zr + dr, zc + dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                nidx = nr * 4 + nc
                start[zero_idx], start[nidx] = start[nidx], start[zero_idx]
                path.append(name)
                t = dfs(g + 1, nidx, name)
                if t == -1:
                    return -1
                if t < min_next:
                    min_next = t
                path.pop()
                start[zero_idx], start[nidx] = start[nidx], start[zero_idx]
        return min_next

    z0 = start.index(0)
    while bound < 80:
        t = dfs(0, z0, "")
        if t == -1:
            return list(path)
        if t >= 10**9:
            return None
        bound = t
    return None

from collections import deque
from typing import Dict, List, Optional, Tuple

# Cyclic 8-neighborhood around a clue cell (clockwise)
RING8 = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def ring_run_lengths(bits: List[int]) -> Tuple[int, ...]:
    """Return sorted cyclic run lengths of 1s in an 8-bit ring (0 if all 0s)."""
    if all(b == 0 for b in bits):
        return (0,)
    if all(b == 1 for b in bits):
        return (8,)
    # Rotate so index 0 is a 0
    z = bits.index(0)
    rot = bits[z:] + bits[:z]
    runs = []
    cur = 0
    for b in rot:
        if b == 1:
            cur += 1
        elif cur > 0:
            runs.append(cur)
            cur = 0
    if cur > 0:
        runs.append(cur)
    return tuple(sorted(runs))


def clue_matches(grid: List[List[int]], r: int, c: int, clue: Tuple[int, ...]) -> bool:
    H, W = len(grid), len(grid[0])
    bits = []
    for dr, dc in RING8:
        nr, nc = r + dr, c + dc
        if 0 <= nr < H and 0 <= nc < W:
            bits.append(1 if grid[nr][nc] == 1 else 0)
        else:
            bits.append(0)
    return ring_run_lengths(bits) == tuple(sorted(clue))


def has_2x2_black(grid: List[List[int]]) -> bool:
    H, W = len(grid), len(grid[0])
    for r in range(H - 1):
        for c in range(W - 1):
            if grid[r][c] == 1 and grid[r + 1][c] == 1 and grid[r][c + 1] == 1 and grid[r + 1][c + 1] == 1:
                return True
    return False


def black_is_connected(grid: List[List[int]]) -> bool:
    H, W = len(grid), len(grid[0])
    blacks = [(r, c) for r in range(H) for c in range(W) if grid[r][c] == 1]
    if not blacks:
        return True
    seen = {blacks[0]}
    q = deque([blacks[0]])
    while q:
        r, c = q.popleft()
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W and grid[nr][nc] == 1 and (nr, nc) not in seen:
                seen.add((nr, nc))
                q.append((nr, nc))
    return len(seen) == len(blacks)


def solve_tapa(H: int, W: int, clues: Dict[Tuple[int, int], Tuple[int, ...]], max_solutions: int = 2) -> List[List[List[int]]]:
    for (r, c) in clues:
        if not (0 <= r < H and 0 <= c < W):
            raise ValueError(f"Clue coordinate {(r, c)} out of bounds")
    # -1 unknown, 0 white, 1 black
    grid = [[-1] * W for _ in range(H)]
    for (r, c) in clues:
        grid[r][c] = 0

    cells = [(r, c) for r in range(H) for c in range(W) if (r, c) not in clues]
    solutions: List[List[List[int]]] = []

    def partial_clue_ok(r: int, c: int, clue: Tuple[int, ...]) -> bool:
        ring_vals = []
        for dr, dc in RING8:
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W:
                ring_vals.append(grid[nr][nc])
            else:
                ring_vals.append(0)
        if -1 not in ring_vals:
            return ring_run_lengths(ring_vals) == tuple(sorted(clue))
        # Quick count bound
        need = 0 if clue == (0,) else sum(clue)
        ones = sum(1 for v in ring_vals if v == 1)
        unk = sum(1 for v in ring_vals if v == -1)
        return ones <= need <= ones + unk

    def local_ok(r: int, c: int) -> bool:
        # 2x2 check around (r, c)
        for dr in (-1, 0):
            for dc in (-1, 0):
                rr, cc = r + dr, c + dc
                if 0 <= rr < H - 1 and 0 <= cc < W - 1:
                    if (grid[rr][cc] == 1 and grid[rr + 1][cc] == 1
                            and grid[rr][cc + 1] == 1 and grid[rr + 1][cc + 1] == 1):
                        return False
        # Neighboring clues
        for dr, dc in RING8:
            nr, nc = r + dr, c + dc
            if (nr, nc) in clues and not partial_clue_ok(nr, nc, clues[(nr, nc)]):
                return False
        return True

    def backtrack(idx: int):
        if len(solutions) >= max_solutions:
            return
        if idx == len(cells):
            if black_is_connected(grid) and all(clue_matches(grid, r, c, cl) for (r, c), cl in clues.items()):
                solutions.append([row[:] for row in grid])
            return
        r, c = cells[idx]
        for val in (1, 0):
            grid[r][c] = val
            if local_ok(r, c):
                backtrack(idx + 1)
        grid[r][c] = -1

    backtrack(0)
    return solutions

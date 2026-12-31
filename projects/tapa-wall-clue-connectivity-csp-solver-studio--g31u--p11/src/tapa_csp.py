from collections import deque
from typing import Dict, List, Tuple

RING_OFFSETS = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def validate_clue(clue: Tuple[int, ...]) -> None:
    if not clue:
        raise ValueError("Clue cannot be empty")
    if any(c < 0 or c > 8 for c in clue):
        raise ValueError(f"Clue values must be in 0..8: {clue}")
    if 0 in clue and len(clue) > 1:
        raise ValueError(f"Zero clue cannot be combined with non-zero runs: {clue}")
    if len(clue) > 1 and (sum(clue) + len(clue)) > 8:
        raise ValueError(f"Clue runs cannot fit in 8-cell ring: {clue}")


def cyclic_runs(bits: List[int]) -> Tuple[int, ...]:
    n = len(bits)
    if all(b == 0 for b in bits):
        return (0,)
    if all(b == 1 for b in bits):
        return (n,)
    start = bits.index(0)
    runs: List[int] = []
    cur = 0
    for k in range(n):
        b = bits[(start + k) % n]
        if b == 1:
            cur += 1
        elif cur > 0:
            runs.append(cur)
            cur = 0
    if cur > 0:
        runs.append(cur)
    return tuple(sorted(runs))


def check_no_2x2_black(grid: List[List[int]]) -> bool:
    h, w = len(grid), len(grid[0])
    for r in range(h - 1):
        for c in range(w - 1):
            if grid[r][c] == 1 and grid[r][c + 1] == 1 and grid[r + 1][c] == 1 and grid[r + 1][c + 1] == 1:
                return False
    return True


def is_black_connected(grid: List[List[int]], treat_unknown_as_black: bool = False) -> bool:
    h, w = len(grid), len(grid[0])
    blacks = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == 1]
    if not blacks:
        return True
    start = blacks[0]
    seen = {start}
    q = deque([start])
    while q:
        r, c = q.popleft()
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and (nr, nc) not in seen:
                if grid[nr][nc] == 1 or (treat_unknown_as_black and grid[nr][nc] == -1):
                    seen.add((nr, nc))
                    q.append((nr, nc))
    return all(b in seen for b in blacks)


def partial_clue_ok(ring_vals: List[int], clue: Tuple[int, ...]) -> bool:
    """V2 fix (R5 #4): prune impossible max-run length and separated completed run counts."""
    need = 0 if clue == (0,) else sum(clue)
    ones = ring_vals.count(1)
    unk = ring_vals.count(-1)
    if ones > need or ones + unk < need:
        return False
    if unk == 0:
        return cyclic_runs(ring_vals) == tuple(sorted(clue))
    if clue == (0,):
        return ones == 0
    # Check max contiguous 1-run in ring cannot exceed max(clue)
    max_allowed = max(clue)
    n = len(ring_vals)
    doubled = ring_vals + ring_vals
    cur = 0
    for b in doubled:
        if b == 1:
            cur += 1
            if cur > max_allowed:
                return False
        else:
            cur = 0
    # Count fully bounded (0 ... 1+ ... 0) completed runs
    if 0 in ring_vals:
        s0 = ring_vals.index(0)
        completed = 0
        i = 0
        while i < n:
            if ring_vals[(s0 + i) % n] == 1:
                j = i
                while j < n and ring_vals[(s0 + j) % n] == 1:
                    j += 1
                if ring_vals[(s0 + j) % n] == 0:
                    completed += 1
                i = j
            else:
                i += 1
        if completed > len(clue):
            return False
    return True


def solve_tapa(height: int, width: int, clues: Dict[Tuple[int, int], Tuple[int, ...]], max_solutions: int = 2) -> List[List[List[int]]]:
    for (r, c), clue in clues.items():
        if not (0 <= r < height and 0 <= c < width):
            raise ValueError(f"Clue coordinate out of bounds: {(r, c)}")
        validate_clue(clue)
    grid = [[-1 for _ in range(width)] for _ in range(height)]
    for (r, c) in clues:
        grid[r][c] = 0
    cells = [(r, c) for r in range(height) for c in range(width) if (r, c) not in clues]
    solutions: List[List[List[int]]] = []

    def check_clues() -> bool:
        for (cr, cc), clue in clues.items():
            ring = []
            for dr, dc in RING_OFFSETS:
                nr, nc = cr + dr, cc + dc
                ring.append(grid[nr][nc] if (0 <= nr < height and 0 <= nc < width) else 0)
            if not partial_clue_ok(ring, clue):
                return False
        return True

    def backtrack(idx: int):
        if len(solutions) >= max_solutions:
            return
        if idx == len(cells):
            if check_no_2x2_black(grid) and check_clues() and is_black_connected(grid, False):
                solutions.append([row[:] for row in grid])
            return
        r, c = cells[idx]
        for val in (1, 0):
            grid[r][c] = val
            if check_no_2x2_black(grid) and check_clues() and is_black_connected(grid, True):
                backtrack(idx + 1)
            grid[r][c] = -1

    backtrack(0)
    return solutions

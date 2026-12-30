import random
from typing import Dict, List, Optional, Tuple

# Tile tuple: (North, East, South, West) edge colors
# Complete 2-color Cohen-Shade-Hiller-Deussen (2003) 8-tile stochastic Wang set (H={0,1}, V={0,1})
COHEN_2COLOR_TILES: List[Tuple[int, int, int, int]] = [
    (0, 0, 0, 0), (0, 0, 1, 1), (0, 1, 0, 1), (0, 1, 1, 0),
    (1, 0, 0, 1), (1, 0, 1, 0), (1, 1, 0, 0), (1, 1, 1, 1),
]

# Jeandel & Rao (2015/2021) smallest known aperiodic set of 11 Wang tiles over 4 colors {0,1,2,3}
# Encoded as (N, E, S, W)
JEANDEL_RAO_11: List[Tuple[int, int, int, int]] = [
    (0, 0, 1, 3), (0, 1, 0, 3), (1, 1, 2, 0), (1, 2, 1, 0),
    (2, 0, 2, 2), (2, 1, 0, 1), (2, 2, 1, 2), (2, 3, 2, 1),
    (3, 0, 3, 2), (3, 2, 3, 3), (3, 3, 1, 0),
]


def tile_stochastic_wang(rows: int, cols: int, tiles: List[Tuple[int, int, int, int]], seed: int = 42) -> List[List[int]]:
    rng = random.Random(seed)
    grid = [[-1] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            cands = []
            for idx, (n, e, s, w) in enumerate(tiles):
                if r > 0 and tiles[grid[r - 1][c]][2] != n:
                    continue
                if c > 0 and tiles[grid[r][c - 1]][1] != w:
                    continue
                cands.append(idx)
            if not cands:
                raise ValueError(f"Dead-end at ({r}, {c}) for non-complete tileset")
            grid[r][c] = rng.choice(cands)
    return grid


def verify_edge_matching(grid: List[List[int]], tiles: List[Tuple[int, int, int, int]]) -> bool:
    rows, cols = len(grid), len(grid[0])
    for r in range(rows):
        for c in range(cols):
            n, e, s, w = tiles[grid[r][c]]
            if r + 1 < rows and s != tiles[grid[r + 1][c]][0]:
                return False
            if c + 1 < cols and e != tiles[grid[r][c + 1]][3]:
                return False
    return True


def solve_wang_backtracking(rows: int, cols: int, tiles: List[Tuple[int, int, int, int]], seed: int = 7) -> Optional[List[List[int]]]:
    rng = random.Random(seed)
    grid = [[-1] * cols for _ in range(rows)]
    order = list(range(len(tiles)))

    def dfs(pos: int) -> bool:
        if pos == rows * cols:
            return True
        r, c = divmod(pos, cols)
        cands = []
        for idx in order:
            n, e, s, w = tiles[idx]
            if r > 0 and tiles[grid[r - 1][c]][2] != n:
                continue
            if c > 0 and tiles[grid[r][c - 1]][1] != w:
                continue
            cands.append(idx)
        rng.shuffle(cands)
        for idx in cands:
            grid[r][c] = idx
            if dfs(pos + 1):
                return True
            grid[r][c] = -1
        return False

    return grid if dfs(0) else None

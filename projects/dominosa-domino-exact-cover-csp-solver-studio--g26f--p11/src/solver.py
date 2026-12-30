"""Dominosa (O.S. Adler, 1874) exact-cover CSP solver & unique-solution puzzle generator."""
from __future__ import annotations
import random
from typing import Dict, List, Optional, Sequence, Set, Tuple

Cell = Tuple[int, int]
Pair = Tuple[int, int]
DominoPlacement = Tuple[Cell, Cell]


def domino_pair(a: int, b: int) -> Pair:
    return (a, b) if a <= b else (b, a)


def all_pairs(order: int) -> List[Pair]:
    return [(i, j) for i in range(order + 1) for j in range(i, order + 1)]


def solve_dominosa(grid: Sequence[Sequence[int]], max_solutions: int = 2) -> List[List[DominoPlacement]]:
    """Solve an (order+1) x (order+2) Dominosa grid via MRV backtracking + forced pair pruning."""
    if not grid or not grid[0]:
        raise ValueError('Empty grid')
    rows = len(grid)
    cols = len(grid[0])
    if any(len(row) != cols for row in grid):
        raise ValueError('Ragged grid')
    order = rows - 1
    if cols != order + 2:
        raise ValueError(f'Expected ({order+1})x({order+2}) grid, got {rows}x{cols}')
    for row in grid:
        for val in row:
            if not (0 <= val <= order):
                raise ValueError(f'Digit {val} out of range 0..{order}')

    needed_pairs = set(all_pairs(order))
    total_dominoes = len(needed_pairs)

    # Precompute all adjacent edges
    edges: List[Tuple[Cell, Cell, Pair]] = []
    cell_edges: Dict[Cell, List[int]] = {(r, c): [] for r in range(rows) for c in range(cols)}
    pair_edges: Dict[Pair, List[int]] = {p: [] for p in needed_pairs}
    for r in range(rows):
        for c in range(cols):
            for nr, nc in ((r, c + 1), (r + 1, c)):
                if nr < rows and nc < cols:
                    p = domino_pair(grid[r][c], grid[nr][nc])
                    if p in pair_edges:
                        idx = len(edges)
                        edges.append(((r, c), (nr, nc), p))
                        cell_edges[(r, c)].append(idx)
                        cell_edges[(nr, nc)].append(idx)
                        pair_edges[p].append(idx)

    used_cells: Set[Cell] = set()
    used_pairs: Set[Pair] = set()
    chosen: List[DominoPlacement] = []
    solutions: List[List[DominoPlacement]] = []

    def backtrack() -> None:
        if len(solutions) >= max_solutions:
            return
        if len(chosen) == total_dominoes:
            solutions.append(list(chosen))
            return

        # MRV across BOTH uncovered cells and unused domino pairs!
        best_cands: Optional[List[int]] = None

        for p in needed_pairs:
            if p in used_pairs:
                continue
            cands = [e for e in pair_edges[p] if edges[e][0] not in used_cells and edges[e][1] not in used_cells]
            if not cands:
                return
            if best_cands is None or len(cands) < len(best_cands):
                best_cands = cands
                if len(best_cands) == 1:
                    break

        if best_cands is None or len(best_cands) > 1:
            for r in range(rows):
                for c in range(cols):
                    cell = (r, c)
                    if cell in used_cells:
                        continue
                    cands = [
                        e for e in cell_edges[cell]
                        if edges[e][2] not in used_pairs
                        and edges[e][0] not in used_cells
                        and edges[e][1] not in used_cells
                    ]
                    if not cands:
                        return
                    if best_cands is None or len(cands) < len(best_cands):
                        best_cands = cands
                        if len(best_cands) == 1:
                            break
                if best_cands is not None and len(best_cands) == 1:
                    break

        assert best_cands is not None
        for e in best_cands:
            c1, c2, p = edges[e]
            used_cells.add(c1)
            used_cells.add(c2)
            used_pairs.add(p)
            chosen.append((c1, c2))
            backtrack()
            chosen.pop()
            used_pairs.remove(p)
            used_cells.remove(c2)
            used_cells.remove(c1)
            if len(solutions) >= max_solutions:
                return

    backtrack()
    return solutions


def _random_tiling(rows: int, cols: int, rng: random.Random) -> List[DominoPlacement]:
    """Generate a random domino tiling of a rows x cols board via randomized backtracking."""
    used = [[False] * cols for _ in range(rows)]
    tiling: List[DominoPlacement] = []

    def dfs() -> bool:
        for r in range(rows):
            for c in range(cols):
                if not used[r][c]:
                    opts = []
                    if c + 1 < cols and not used[r][c + 1]:
                        opts.append((r, c + 1))
                    if r + 1 < rows and not used[r + 1][c]:
                        opts.append((r + 1, c))
                    rng.shuffle(opts)
                    for nr, nc in opts:
                        used[r][c] = used[nr][nc] = True
                        tiling.append(((r, c), (nr, nc)))
                        if dfs():
                            return True
                        tiling.pop()
                        used[r][c] = used[nr][nc] = False
                    return False
        return True

    assert dfs()
    return tiling


def generate_unique_dominosa(order: int = 4, seed: int = 2611, max_attempts: int = 300) -> Tuple[List[List[int]], List[DominoPlacement]]:
    """Generate a Dominosa puzzle of given order guaranteed to have a unique solution."""
    rng = random.Random(seed)
    rows, cols = order + 1, order + 2
    pairs = all_pairs(order)
    for _ in range(max_attempts):
        tiling = _random_tiling(rows, cols, rng)
        shuffled = pairs[:]
        rng.shuffle(shuffled)
        grid = [[0] * cols for _ in range(rows)]
        for ((r1, c1), (r2, c2)), (a, b) in zip(tiling, shuffled):
            if rng.random() < 0.5:
                a, b = b, a
            grid[r1][c1] = a
            grid[r2][c2] = b
        sols = solve_dominosa(grid, max_solutions=2)
        if len(sols) == 1:
            return grid, sols[0]
    raise RuntimeError("Could not find unique Dominosa puzzle within max_attempts")


def verify_solution(grid: Sequence[Sequence[int]], placements: Sequence[DominoPlacement]) -> bool:
    rows, cols = len(grid), len(grid[0])
    order = rows - 1
    seen_cells: Set[Cell] = set()
    seen_pairs: Set[Pair] = set()
    for (r1, c1), (r2, c2) in placements:
        if not (0 <= r1 < rows and 0 <= c1 < cols and 0 <= r2 < rows and 0 <= c2 < cols):
            return False
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            return False
        if (r1, c1) in seen_cells or (r2, c2) in seen_cells:
            return False
        seen_cells.add((r1, c1))
        seen_cells.add((r2, c2))
        seen_pairs.add(domino_pair(grid[r1][c1], grid[r2][c2]))
    return len(seen_cells) == rows * cols and seen_pairs == set(all_pairs(order))

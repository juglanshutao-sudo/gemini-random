"""Nikoli LITS CSP Solver: 1 tetromino (L/I/T/S) per region, no adjacent same-shape, no 2x2, single connected wall."""
from __future__ import annotations
from collections import deque
from itertools import combinations
from typing import Dict, List, Optional, Set, Tuple
import os

TETROMINO_CANONICAL: Dict[Tuple[Tuple[int, int], ...], str] = {}

def _normalize(cells: Tuple[Tuple[int, int], ...]) -> Tuple[Tuple[int, int], ...]:
    min_r = min(r for r, _ in cells)
    min_c = min(c for _, c in cells)
    return tuple(sorted((r - min_r, c - min_c) for r, c in cells))

def _all_orientations(base: List[Tuple[int, int]]) -> Set[Tuple[Tuple[int, int], ...]]:
    out = set()
    pts = list(base)
    for _ in range(4):
        out.add(_normalize(tuple(pts)))
        out.add(_normalize(tuple((r, -c) for r, c in pts)))
        pts = [(c, -r) for r, c in pts]
    return out

for shape_name, coords in {
    "L": [(0, 0), (1, 0), (2, 0), (2, 1)],
    "I": [(0, 0), (1, 0), (2, 0), (3, 0)],
    "T": [(0, 0), (0, 1), (0, 2), (1, 1)],
    "S": [(0, 1), (0, 2), (1, 0), (1, 1)],
}.items():
    for orient in _all_orientations(coords):
        TETROMINO_CANONICAL[orient] = shape_name


def classify_tetromino(cells: Tuple[Tuple[int, int], ...]) -> Optional[str]:
    if len(cells) != 4:
        return None
    return TETROMINO_CANONICAL.get(_normalize(cells))


def is_connected(cells: Set[Tuple[int, int]]) -> bool:
    if not cells:
        return True
    start = next(iter(cells))
    seen = {start}
    q = deque([start])
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nb = (r + dr, c + dc)
            if nb in cells and nb not in seen:
                seen.add(nb)
                q.append(nb)
    return len(seen) == len(cells)


def has_2x2_block(cells: Set[Tuple[int, int]]) -> bool:
    for r, c in cells:
        if (r + 1, c) in cells and (r, c + 1) in cells and (r + 1, c + 1) in cells:
            return True
    return False


def solve_lits(region_grid: List[List[int]]) -> Optional[Dict[int, Tuple[str, Tuple[Tuple[int, int], ...]]]]:
    rows, cols = len(region_grid), len(region_grid[0])
    regions: Dict[int, List[Tuple[int, int]]] = {}
    for r in range(rows):
        for c in range(cols):
            regions.setdefault(region_grid[r][c], []).append((r, c))

    # Candidate valid L/I/T/S tetrominoes per region
    candidates: Dict[int, List[Tuple[str, Tuple[Tuple[int, int], ...]]]] = {}
    for rid, cells in regions.items():
        cands = []
        for comb in combinations(cells, 4):
            shape = classify_tetromino(comb)
            if shape is not None:
                cands.append((shape, comb))
        if not cands:
            return None
        candidates[rid] = cands

    order = sorted(regions.keys(), key=lambda rid: len(candidates[rid]))
    chosen: Dict[int, Tuple[str, Tuple[Tuple[int, int], ...]]] = {}
    shaded: Set[Tuple[int, int]] = set()
    cell_shape: Dict[Tuple[int, int], str] = {}

    def backtrack(idx: int) -> bool:
        if idx == len(order):
            return is_connected(shaded)
        rid = order[idx]
        for shape, comb in candidates[rid]:
            # Check no adjacent cell from another region has the same shape
            conflict = False
            for r, c in comb:
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nb = (r + dr, c + dc)
                    if nb in cell_shape and region_grid[nb[0]][nb[1]] != rid and cell_shape[nb] == shape:
                        conflict = True
                        break
                if conflict:
                    break
            if conflict:
                continue
            shaded.update(comb)
            if has_2x2_block(shaded):
                shaded.difference_update(comb)
                continue
            for cell in comb:
                cell_shape[cell] = shape
            chosen[rid] = (shape, comb)
            if backtrack(idx + 1):
                return True
            del chosen[rid]
            for cell in comb:
                del cell_shape[cell]
            shaded.difference_update(comb)
        return False

    return chosen if backtrack(0) else None


SAMPLE_GRID_6X6 = [
    [0, 0, 0, 1, 1, 1],
    [0, 0, 2, 1, 1, 1],
    [0, 2, 2, 2, 3, 1],
    [4, 2, 2, 3, 3, 3],
    [4, 4, 4, 3, 3, 5],
    [4, 4, 5, 5, 5, 5],
]


def render_preview(out_png: str) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    sol = solve_lits(SAMPLE_GRID_6X6)
    assert sol is not None, "Sample LITS grid must be solvable"
    rows, cols = len(SAMPLE_GRID_6X6), len(SAMPLE_GRID_6X6[0])
    palette = {"L": "#2563eb", "I": "#059669", "T": "#d97706", "S": "#9333ea"}
    cell_to_shape = {cell: shape for shape, cells in sol.values() for cell in cells}

    fig, ax = plt.subplots(figsize=(5.6, 5.6), dpi=140)
    for r in range(rows):
        for c in range(cols):
            shape = cell_to_shape.get((r, c))
            face = palette[shape] if shape else "#f8fafc"
            ax.add_patch(Rectangle((c, rows - 1 - r), 1, 1, facecolor=face, edgecolor="#cbd5e1", lw=0.8))
            if shape:
                ax.text(c + 0.5, rows - 1 - r + 0.5, shape, ha="center", va="center", color="white", fontsize=14, fontweight="bold")
    # Thick region borders
    for r in range(rows):
        for c in range(cols):
            rid = SAMPLE_GRID_6X6[r][c]
            y = rows - 1 - r
            if r == 0 or SAMPLE_GRID_6X6[r - 1][c] != rid:
                ax.plot([c, c + 1], [y + 1, y + 1], color="#0f172a", lw=2.6)
            if r == rows - 1 or SAMPLE_GRID_6X6[r + 1][c] != rid:
                ax.plot([c, c + 1], [y, y], color="#0f172a", lw=2.6)
            if c == 0 or SAMPLE_GRID_6X6[r][c - 1] != rid:
                ax.plot([c, c], [y, y + 1], color="#0f172a", lw=2.6)
            if c == cols - 1 or SAMPLE_GRID_6X6[r][c + 1] != rid:
                ax.plot([c + 1, c + 1], [y, y + 1], color="#0f172a", lw=2.6)
    ax.set_xlim(0, cols)
    ax.set_ylim(0, rows)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Nikoli LITS 6x6 CSP Solution (L / I / T / S)", fontsize=12, fontweight="bold", pad=10)
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)
    return {str(k): {"shape": v[0], "cells": [list(c) for c in v[1]]} for k, v in sol.items()}


if __name__ == "__main__":
    out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(render_preview(os.path.join(out, "preview.png")))

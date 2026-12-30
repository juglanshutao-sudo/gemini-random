"""Generalized multi-color Langton's Ant & 2D Turmite simulator."""

from __future__ import annotations

DIRS = [(0, -1), (1, 0), (0, 1), (-1, 0)]  # N, E, S, W


def simulate_langton(rule: str = "RL", steps: int = 11000) -> dict:
    if not rule or any(c not in ("L", "R") for c in rule):
        raise ValueError("rule must be non-empty string of 'L' and 'R'")
    k = len(rule)
    grid: dict[tuple[int, int], int] = {}
    x = y = d = 0
    for _ in range(steps):
        c = grid.get((x, y), 0)
        d = (d + (1 if rule[c] == "R" else -1)) % 4
        grid[(x, y)] = (c + 1) % k
        dx, dy = DIRS[d]
        x += dx
        y += dy
    xs = [p[0] for p in grid] or [0]
    ys = [p[1] for p in grid] or [0]
    return {
        "final_pos": (x, y),
        "visited_cells": len(grid),
        "bbox": (min(xs), max(xs), min(ys), max(ys)),
        "grid": grid,
    }

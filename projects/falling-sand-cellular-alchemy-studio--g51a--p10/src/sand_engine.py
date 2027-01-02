"""Falling Sand cellular automata engine: Empty(0), Sand(1), Water(2), Stone(3), Wood(4), Fire(5)."""

from __future__ import annotations
import random

EMPTY, SAND, WATER, STONE, WOOD, FIRE = 0, 1, 2, 3, 4, 5


class FallingSandWorld:
    def __init__(self, width: int = 64, height: int = 48, seed: int = 42):
        if width < 4 or height < 4:
            raise ValueError("Grid must be at least 4x4.")
        self.width = width
        self.height = height
        self.rng = random.Random(seed)
        self.grid = [[EMPTY] * width for _ in range(height)]
        self.step_count = 0

    def paint(self, cx: int, cy: int, mat: int, radius: int = 1) -> None:
        if isinstance(mat, bool) or mat not in (EMPTY, SAND, WATER, STONE, WOOD, FIRE):
            raise ValueError(f"Unknown material: {mat}")
        if radius < 0:
            raise ValueError("radius must be >= 0")
        for r in range(max(0, cy - radius), min(self.height, cy + radius + 1)):
            for c in range(max(0, cx - radius), min(self.width, cx + radius + 1)):
                if (r - cy) ** 2 + (c - cx) ** 2 <= radius * radius + 1:
                    self.grid[r][c] = mat

    def count(self, mat: int) -> int:
        return sum(cell == mat for row in self.grid for cell in row)

    def step(self) -> None:
        h, w, g = self.height, self.width, self.grid
        moved = [[False] * w for _ in range(h)]
        self.step_count += 1
        for r in range(h - 1, -1, -1):
            cols = list(range(w)) if (self.step_count + r) % 2 == 0 else list(range(w - 1, -1, -1))
            for c in cols:
                if moved[r][c]:
                    continue
                cell = g[r][c]
                if cell == SAND:
                    if r + 1 < h and g[r + 1][c] in (EMPTY, WATER):
                        g[r][c], g[r + 1][c] = g[r + 1][c], SAND
                        moved[r + 1][c] = True
                    else:
                        dirs = (-1, 1) if self.rng.random() < 0.5 else (1, -1)
                        for dc in dirs:
                            nc = c + dc
                            if r + 1 < h and 0 <= nc < w and g[r + 1][nc] in (EMPTY, WATER):
                                g[r][c], g[r + 1][nc] = g[r + 1][nc], SAND
                                moved[r + 1][nc] = True
                                break
                elif cell == WATER:
                    if r + 1 < h and g[r + 1][c] == EMPTY:
                        g[r + 1][c], g[r][c] = WATER, EMPTY
                        moved[r + 1][c] = True
                    else:
                        dirs = (-1, 1) if self.rng.random() < 0.5 else (1, -1)
                        placed = False
                        for dc in dirs:
                            nc = c + dc
                            if r + 1 < h and 0 <= nc < w and g[r + 1][nc] == EMPTY:
                                g[r + 1][nc], g[r][c] = WATER, EMPTY
                                moved[r + 1][nc] = True
                                placed = True
                                break
                        if not placed:
                            for dc in dirs:
                                nc = c + dc
                                if 0 <= nc < w and g[r][nc] == EMPTY:
                                    g[r][nc], g[r][c] = WATER, EMPTY
                                    moved[r][nc] = True
                                    break
                elif cell == FIRE:
                    # Extinguish next to water, ignite adjacent wood, otherwise rise/decay
                    extinguished = False
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < h and 0 <= nc < w:
                            if g[nr][nc] == WATER:
                                g[r][c] = EMPTY
                                extinguished = True
                                break
                            if g[nr][nc] == WOOD and self.rng.random() < 0.35:
                                g[nr][nc] = FIRE
                                moved[nr][nc] = True
                    if not extinguished:
                        if self.rng.random() < 0.25:
                            g[r][c] = EMPTY
                        elif r > 0 and g[r - 1][c] == EMPTY:
                            g[r - 1][c], g[r][c] = FIRE, EMPTY
                            moved[r - 1][c] = True

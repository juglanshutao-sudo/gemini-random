"""Reynolds Boids Flocking Simulation with Uniform Spatial-Hash Neighbor Lookup."""
from __future__ import annotations
import math
from collections import defaultdict
import numpy as np


class BoidFlock:
    def __init__(self, n: int = 60, width: float = 400.0, height: float = 400.0, max_speed: float = 4.0, seed: int = 0):
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValueError("n must be int >= 1")
        if width <= 0 or height <= 0 or max_speed <= 0:
            raise ValueError("dimensions and max_speed must be > 0")
        rng = np.random.default_rng(int(seed))
        self.width, self.height, self.max_speed = float(width), float(height), float(max_speed)
        self.pos = np.column_stack([rng.uniform(0.0, width, n), rng.uniform(0.0, height, n)])
        ang = rng.uniform(0.0, 2.0 * math.pi, n)
        self.vel = np.column_stack([np.cos(ang), np.sin(ang)]) * (0.7 * max_speed)

    def step(self, radius: float = 45.0, sep_radius: float = 18.0, w_sep: float = 1.6, w_ali: float = 1.0, w_coh: float = 0.8) -> None:
        if radius <= 0 or sep_radius <= 0:
            raise ValueError("radii must be > 0")
        cell = radius
        grid = defaultdict(list)
        n = len(self.pos)
        for i in range(n):
            grid[(int(self.pos[i, 0] // cell), int(self.pos[i, 1] // cell))].append(i)
        acc = np.zeros_like(self.vel)
        r2, sr2 = radius * radius, sep_radius * sep_radius
        for i in range(n):
            cx, cy = int(self.pos[i, 0] // cell), int(self.pos[i, 1] // cell)
            sep = np.zeros(2); ali = np.zeros(2); coh = np.zeros(2); cnt = 0
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for j in grid.get((cx + dx, cy + dy), ()):
                        if j == i:
                            continue
                        diff = self.pos[i] - self.pos[j]
                        d2 = float(diff[0] * diff[0] + diff[1] * diff[1])
                        if 1e-9 < d2 < r2:
                            cnt += 1
                            ali += self.vel[j]
                            coh += self.pos[j]
                            if d2 < sr2:
                                sep += diff / math.sqrt(d2)
            if cnt > 0:
                ali = ali / cnt - self.vel[i]
                coh = (coh / cnt - self.pos[i]) * 0.02
                acc[i] = w_sep * sep + w_ali * ali + w_coh * coh
        self.vel += acc * 0.2
        spd = np.linalg.norm(self.vel, axis=1, keepdims=True)
        too_fast = spd > self.max_speed
        self.vel = np.where(too_fast, self.vel / np.maximum(spd, 1e-9) * self.max_speed, self.vel)
        self.pos = (self.pos + self.vel) % np.array([self.width, self.height])

    def polarization(self) -> float:
        spd = np.maximum(np.linalg.norm(self.vel, axis=1, keepdims=True), 1e-9)
        unit = self.vel / spd
        return float(np.linalg.norm(unit.mean(axis=0)))

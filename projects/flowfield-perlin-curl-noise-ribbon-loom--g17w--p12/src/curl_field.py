"""2D Divergence-Free Curl Noise & Perlin Vector-Field Engine."""
from __future__ import annotations

import argparse
import json
import math
from typing import List, Tuple

import numpy as np


class Perlin2D:
    """Deterministic 2D Perlin gradient noise with C2 quintic fade."""

    def __init__(self, seed: int = 42) -> None:
        rng = np.random.default_rng(seed)
        perm = rng.permutation(256).astype(np.int32)
        self.p = np.concatenate([perm, perm])
        angles = np.linspace(0.0, 2.0 * math.pi, 256, endpoint=False)
        self.gx = np.cos(angles)
        self.gy = np.sin(angles)

    @staticmethod
    def _fade(t: float) -> float:
        return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)

    def noise(self, x: float, y: float) -> float:
        xi = int(math.floor(x)) & 255
        yi = int(math.floor(y)) & 255
        xf = x - math.floor(x)
        yf = y - math.floor(y)
        u = self._fade(xf)
        v = self._fade(yf)

        aa = self.p[self.p[xi] + yi]
        ab = self.p[self.p[xi] + yi + 1]
        ba = self.p[self.p[xi + 1] + yi]
        bb = self.p[self.p[xi + 1] + yi + 1]

        d_aa = self.gx[aa] * xf + self.gy[aa] * yf
        d_ba = self.gx[ba] * (xf - 1.0) + self.gy[ba] * yf
        d_ab = self.gx[ab] * xf + self.gy[ab] * (yf - 1.0)
        d_bb = self.gx[bb] * (xf - 1.0) + self.gy[bb] * (yf - 1.0)

        x1 = d_aa + u * (d_ba - d_aa)
        x2 = d_ab + u * (d_bb - d_ab)
        return x1 + v * (x2 - x1)

    def fbm(self, x: float, y: float, octaves: int = 3) -> float:
        if octaves < 1:
            raise ValueError('octaves must be >= 1')
        total = 0.0
        amp = 1.0
        freq = 1.0
        norm = 0.0
        for _ in range(octaves):
            total += amp * self.noise(x * freq, y * freq)
            norm += amp
            amp *= 0.5
            freq *= 2.0
        return total / max(norm, 1e-12)

    def curl(self, x: float, y: float, eps: float = 1e-4, octaves: int = 3) -> Tuple[float, float]:
        if eps <= 0:
            raise ValueError('eps must be > 0')
        dpsi_dy = (self.fbm(x, y + eps, octaves) - self.fbm(x, y - eps, octaves)) / (2.0 * eps)
        dpsi_dx = (self.fbm(x + eps, y, octaves) - self.fbm(x - eps, y, octaves)) / (2.0 * eps)
        return (dpsi_dy, -dpsi_dx)

    def divergence(self, x: float, y: float, h: float = 1e-4, octaves: int = 3) -> float:
        if h <= 0:
            raise ValueError('h must be > 0')
        vx_p, _ = self.curl(x + h, y, octaves=octaves)
        vx_m, _ = self.curl(x - h, y, octaves=octaves)
        _, vy_p = self.curl(x, y + h, octaves=octaves)
        _, vy_m = self.curl(x, y - h, octaves=octaves)
        return (vx_p - vx_m) / (2.0 * h) + (vy_p - vy_m) / (2.0 * h)

    def advect_rk4(
        self, x0: float, y0: float, dt: float = 0.05, steps: int = 40, octaves: int = 3
    ) -> List[Tuple[float, float]]:
        pts = [(x0, y0)]
        x, y = x0, y0
        for _ in range(steps):
            k1x, k1y = self.curl(x, y, octaves=octaves)
            k2x, k2y = self.curl(x + 0.5 * dt * k1x, y + 0.5 * dt * k1y, octaves=octaves)
            k3x, k3y = self.curl(x + 0.5 * dt * k2x, y + 0.5 * dt * k2y, octaves=octaves)
            k4x, k4y = self.curl(x + dt * k3x, y + dt * k3y, octaves=octaves)
            x += (dt / 6.0) * (k1x + 2.0 * k2x + 2.0 * k3x + k4x)
            y += (dt / 6.0) * (k1y + 2.0 * k2y + 2.0 * k3y + k4y)
            pts.append((x, y))
        return pts


def main() -> None:
    ap = argparse.ArgumentParser(description="Curl Noise Flow Field Diagnostics")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    p = Perlin2D(seed=args.seed)
    divs = [abs(p.divergence(0.3 * i + 0.17, 0.4 * j + 0.23)) for i in range(6) for j in range(6)]
    ribbon = p.advect_rk4(0.5, 0.5, dt=0.05, steps=20)
    print(json.dumps({"max_abs_divergence": max(divs), "ribbon_points": len(ribbon)}, indent=2))


if __name__ == "__main__":
    main()

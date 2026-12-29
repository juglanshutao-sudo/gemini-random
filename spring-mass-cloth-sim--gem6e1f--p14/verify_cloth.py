#!/usr/bin/env python3
"""Numerical stability & constraint-error verification for Verlet Cloth Simulator (Batch 4 P14).
Aligned with index.html defaults: 22x14 grid, spacing=22, iters=5, gravity=0.35,
sinusoidal wind=0.08, damping=0.99, and canvas boundary clamping [12, 848] x [12, 508].
"""
import json
import math
import unittest


def simulate_cloth(
    steps: int = 300,
    iters: int = 5,
    cols: int = 22,
    rows: int = 14,
    spacing: float = 22.0,
    gravity: float = 0.35,
    wind: float = 0.08,
):
    W, H = 860.0, 520.0
    start_x = (W - (cols - 1) * spacing) / 2.0
    start_y = 44.0
    pts = []
    for y in range(rows):
        for x in range(cols):
            px, py = start_x + x * spacing, start_y + y * spacing
            pts.append([px, py, px, py, y == 0 and (x % 3 == 0 or x == cols - 1)])
    links = []
    for y in range(rows):
        for x in range(cols):
            idx = y * cols + x
            if x < cols - 1:
                links.append((idx, idx + 1, spacing))
            if y < rows - 1:
                links.append((idx, idx + cols, spacing))

    for step in range(steps):
        gust = wind * (1.0 + 0.5 * math.sin(step * 0.05))
        for p in pts:
            if p[4]:
                continue
            vx = (p[0] - p[2]) * 0.99
            vy = (p[1] - p[3]) * 0.99
            p[2], p[3] = p[0], p[1]
            p[0] += vx + gust
            p[1] += vy + gravity
            p[0] = max(12.0, min(W - 12.0, p[0]))
            p[1] = max(12.0, min(H - 12.0, p[1]))
        for _ in range(iters):
            for a_i, b_i, rest in links:
                a, b = pts[a_i], pts[b_i]
                dx, dy = b[0] - a[0], b[1] - a[1]
                d = math.hypot(dx, dy) or 1e-6
                diff = (d - rest) / d
                if not a[4] and not b[4]:
                    a[0] += dx * 0.5 * diff
                    a[1] += dy * 0.5 * diff
                    b[0] -= dx * 0.5 * diff
                    b[1] -= dy * 0.5 * diff
                elif not a[4]:
                    a[0] += dx * diff
                    a[1] += dy * diff
                elif not b[4]:
                    b[0] -= dx * diff
                    b[1] -= dy * diff

    max_stretch = max(
        abs(math.hypot(pts[b][0] - pts[a][0], pts[b][1] - pts[a][1]) - rest) / rest
        for a, b, rest in links
    )
    all_finite = all(math.isfinite(p[0]) and math.isfinite(p[1]) for p in pts)
    return {
        "grid": f"{cols}x{rows}",
        "iters": iters,
        "wind": wind,
        "all_finite": all_finite,
        "max_relative_stretch": round(max_stretch, 5),
    }


class TestClothSim(unittest.TestCase):
    def test_verlet_cloth_default_html_params(self):
        res = simulate_cloth()
        self.assertTrue(res["all_finite"])
        self.assertLess(res["max_relative_stretch"], 0.15)

    def test_verlet_cloth_extreme_wind_stability(self):
        res = simulate_cloth(wind=0.60, iters=6)
        self.assertTrue(res["all_finite"])
        self.assertLess(res["max_relative_stretch"], 0.20)


if __name__ == "__main__":
    print(json.dumps(simulate_cloth(), indent=2))
    unittest.main(verbosity=2)

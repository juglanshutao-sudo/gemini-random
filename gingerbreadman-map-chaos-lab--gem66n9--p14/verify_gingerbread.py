#!/usr/bin/env python3
"""P14: Devaney (1988) Gingerbreadman Map Area-Preserving Chaos Verifier"""
import math

def lyapunov_gingerbread(x0: float, y0: float, steps: int = 50000):
    x, y = x0, y0
    vx, vy = 1.0, 0.0
    lyap_sum, max_r = 0.0, 0.0
    for _ in range(steps):
        s = 1.0 if x >= 0.0 else -1.0
        nvx, nvy = s * vx - vy, vx
        nrm = math.hypot(nvx, nvy)
        lyap_sum += math.log(nrm)
        vx, vy = nvx / nrm, nvy / nrm
        x, y = 1.0 - y + abs(x), x
        max_r = max(max_r, math.hypot(x, y))
    return lyap_sum / steps, max_r

if __name__ == "__main__":
    for label, x0, y0 in [("chaotic_sea_1", -0.1, 0.0), ("chaotic_sea_2", 0.5, -0.3), ("periodic_island", 1.0, 1.0)]:
        l1, mr = lyapunov_gingerbread(x0, y0)
        print(f"{label:<16} ({x0:+.1f},{y0:+.1f}) | lambda1={l1:+.5f} | maxR={mr:.3f}")
        if label.startswith("chaotic"):
            assert l1 > 0.05, f"Expected positive Lyapunov on {label}, got {l1}"
        else:
            assert abs(l1) < 1e-4, f"Expected zero Lyapunov on {label}, got {l1}"
    print("GINGERBREADMAN VERIFIER PASS")

#!/usr/bin/env python3
"""Numerical Calculus-of-Variations Verifier for the Brachistochrone Problem (Cycloid vs Line vs Parabola vs Parabola & Line)."""
import json
import math
import sys

G = 9.81


def solve_cycloid(x_end: float, y_end: float):
    target = x_end / y_end
    lo, hi = 1e-4, 2.0 * math.pi - 1e-4
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if (mid - math.sin(mid)) / (1.0 - math.cos(mid)) < target:
            lo = mid
        else:
            hi = mid
    th_max = 0.5 * (lo + hi)
    r = y_end / (1.0 - math.cos(th_max))
    return r, th_max


def integrate_time(fn, n: int = 4000) -> float:
    t = 0.0
    px, py = fn(0.0)
    for i in range(1, n + 1):
        x, y = fn(i / n)
        ds = math.hypot(x - px, y - py)
        ym = 0.5 * (y + py)
        if ym > 1e-12:
            t += ds / math.sqrt(2.0 * G * ym)
        px, py = x, y
    return t


def main() -> int:
    cases = [(2.0, 2.0), (4.0, 2.0), (6.0, 1.5)]
    out = []
    for x_end, y_end in cases:
        r, th_max = solve_cycloid(x_end, y_end)
        t_exact_cyc = th_max * math.sqrt(r / G)  # Exact analytical cycloid descent time!
        t_num_cyc = integrate_time(lambda u: (r * (u * th_max - math.sin(u * th_max)), r * (1.0 - math.cos(u * th_max))))
        t_line = math.sqrt(2.0 * (x_end ** 2 + y_end ** 2) / (G * y_end))
        t_para = integrate_time(lambda u: (u * x_end, y_end * (2.0 * u - u * u)))
        assert abs(t_num_cyc - t_exact_cyc) < 1e-3, f"Cycloid quadrature error: {t_num_cyc} vs {t_exact_cyc}"
        assert t_exact_cyc < t_para < t_line, f"Brachistochrone optimality violated: {t_exact_cyc}, {t_para}, {t_line}"
        out.append({
            "X": x_end, "Y": y_end,
            "cycloid_exact_s": round(t_exact_cyc, 5),
            "cycloid_quad_s": round(t_num_cyc, 5),
            "parabola_s": round(t_para, 5),
            "line_s": round(t_line, 5),
            "speedup_vs_line_pct": round((t_line - t_exact_cyc) / t_line * 100.0, 2),
        })
    print(json.dumps({"cases": out, "status": "PASS"}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

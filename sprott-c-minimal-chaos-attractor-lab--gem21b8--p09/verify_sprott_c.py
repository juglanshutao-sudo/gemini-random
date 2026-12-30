#!/usr/bin/env python3
"""Numerical RK4 verification for Sprott Case C chaotic attractor."""
import json, math


def deriv(s, c=1.0):
    x, y, z = s
    return (y * z, x - y, c - x * x)


def rk4(s, dt, c=1.0):
    k1 = deriv(s, c)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], c)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], c)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], c)
    return [s[i] + dt * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) / 6.0 for i in range(3)]


def main():
    s1 = [0.1, 0.1, 0.1]
    s2 = [0.1001, 0.1, 0.1]
    max_r = 0.0
    max_div = 0.0
    for _ in range(10000):
        s1 = rk4(s1, 0.02, 1.0)
        s2 = rk4(s2, 0.02, 1.0)
        r = math.sqrt(sum(v * v for v in s1))
        assert math.isfinite(r) and r < 25.0
        max_r = max(max_r, r)
        max_div = max(max_div, math.sqrt(sum((s1[i] - s2[i]) ** 2 for i in range(3))))

    for c in (0.80, 0.95, 1.00, 1.15, 1.30):
        s = [0.1, 0.1, 0.1]
        for _ in range(9000):
            s = rk4(s, 0.02, c)
            r = math.sqrt(sum(v * v for v in s))
            assert math.isfinite(r) and r < 30.0, f"Diverged at c={c}: r={r}"

    assert max_div > 1.0, f"Expected chaotic divergence > 1.0, got {max_div}"
    print(json.dumps({"status": "PASS", "max_radius": round(max_r, 4), "chaos_max_div": round(max_div, 4), "slider_range_bounded": True}))


if __name__ == "__main__":
    main()

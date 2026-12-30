#!/usr/bin/env python3
"""Numerical RK4 verification for Rucklidge double-convection chaotic attractor."""
import json, math


def deriv(s, k=2.0, l=6.7):
    x, y, z = s
    return (-k * x + l * y - y * z, x, -z + y * y)


def rk4(s, dt, k=2.0, l=6.7):
    k1 = deriv(s, k, l)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], k, l)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], k, l)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], k, l)
    return [s[i] + dt * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) / 6.0 for i in range(3)]


def main():
    s1 = [1.0, 0.0, 4.5]
    s2 = [1.0001, 0.0, 4.5]
    max_r = 0.0
    max_div = 0.0
    for _ in range(12000):
        s1 = rk4(s1, 0.01, 2.0, 6.7)
        s2 = rk4(s2, 0.01, 2.0, 6.7)
        r = math.sqrt(sum(v * v for v in s1))
        assert math.isfinite(r) and r < 50.0
        max_r = max(max_r, r)
        max_div = max(max_div, math.sqrt(sum((s1[i] - s2[i]) ** 2 for i in range(3))))

    for k in (1.6, 2.0, 2.6):
        for l in (5.5, 6.7, 8.0):
            s = [1.0, 0.0, 4.5]
            for _ in range(9000):
                s = rk4(s, 0.01, k, l)
                r = math.sqrt(sum(v * v for v in s))
                assert math.isfinite(r) and r < 60.0, f"Diverged at k={k}, l={l}: r={r}"

    assert max_div > 1.0, f"Expected chaotic divergence > 1.0, got {max_div}"
    print(json.dumps({"status": "PASS", "max_radius": round(max_r, 4), "chaos_max_div": round(max_div, 4), "slider_range_bounded": True}))


if __name__ == "__main__":
    main()

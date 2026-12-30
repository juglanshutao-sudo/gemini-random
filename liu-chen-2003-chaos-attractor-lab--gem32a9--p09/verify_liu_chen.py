#!/usr/bin/env python3
"""25-point boundedness & Benettin Lyapunov verifier for Liu-Chen (2003) chaotic system."""
import math
import sys


def deriv(s, a, c, b=-10.0):
    x, y, z = s
    return (a * x + y * z, b * y - x * z, c * z - x * y)


def rk4_step(s, a, c, dt):
    k1 = deriv(s, a, c)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], a, c)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], a, c)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], a, c)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]


def run_point(a, c, dt=0.005, trans=1000, steps=4000, eps=1e-7):
    s = [1.0, 1.0, 1.0]
    p = [1.0 + eps, 1.0, 1.0]
    lyap = 0.0
    max_r = 0.0
    for i in range(trans + steps):
        s = rk4_step(s, a, c, dt)
        p = rk4_step(p, a, c, dt)
        r = math.sqrt(sum(v * v for v in s))
        if not math.isfinite(r) or r > 200.0:
            return False, 0.0, r
        if i == trans - 1:
            p = [s[0] + eps, s[1], s[2]]
        elif i >= trans:
            if r > max_r:
                max_r = r
            d = math.sqrt(sum((p[j] - s[j]) ** 2 for j in range(3)))
            if d > 0:
                lyap += math.log(d / eps)
                p = [s[j] + (p[j] - s[j]) * (eps / d) for j in range(3)]
    return True, lyap / (steps * dt), max_r


def main() -> int:
    a_vals = [4.6, 4.8, 5.0, 5.2, 5.4]
    c_vals = [-4.2, -4.0, -3.8, -3.6, -3.4]
    ok = 0
    for a in a_vals:
        for c in c_vals:
            bounded, lam, mr = run_point(a, c)
            if bounded:
                ok += 1
            if a == 5.0 and c == -3.8:
                print(f"Default (a=5.0, c=-3.8): bounded={bounded}, lambda1={lam:.4f}, max_r={mr:.2f}")
                assert bounded and lam > 0.05
    print(f"Grid boundedness: {ok}/25")
    assert ok == 25, f"Expected 25/25 bounded, got {ok}/25"
    return 0


if __name__ == "__main__":
    sys.exit(main())

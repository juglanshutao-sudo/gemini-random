#!/usr/bin/env python3
"""25-point boundedness & Benettin Lyapunov verifier for TSUCS1 (Lu & Chen 2006) system."""
import math
import sys


def deriv(s, a, f, c=0.833, d=0.5, e=0.65):
    x, y, z = s
    return (a * (y - x) + d * x * z, f * y - x * z, c * z + x * y - e * x * x)


def rk4_step(s, a, f, dt):
    k1 = deriv(s, a, f)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], a, f)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], a, f)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], a, f)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]


def run_point(a, f, dt=0.001, trans=2000, steps=6000, eps=1e-7):
    s = [0.1, 1.0, -0.1]
    p = [0.1 + eps, 1.0, -0.1]
    lyap = 0.0
    max_r = 0.0
    for i in range(trans + steps):
        s = rk4_step(s, a, f, dt)
        p = rk4_step(p, a, f, dt)
        r = math.sqrt(sum(v * v for v in s))
        if not math.isfinite(r) or r > 500.0:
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
    a_vals = [38.0, 39.0, 40.0, 41.0, 42.0]
    f_vals = [18.0, 19.0, 20.0, 21.0, 22.0]
    ok = 0
    for a in a_vals:
        for f in f_vals:
            bounded, lam, mr = run_point(a, f)
            if bounded:
                ok += 1
            if a == 40.0 and f == 20.0:
                print(f"Default (a=40.0, f=20.0): bounded={bounded}, lambda1={lam:.4f}, max_r={mr:.2f}")
                assert bounded and lam > 0.05
    print(f"Grid boundedness: {ok}/25")
    assert ok == 25, f"Expected 25/25 bounded, got {ok}/25"
    return 0


if __name__ == "__main__":
    sys.exit(main())

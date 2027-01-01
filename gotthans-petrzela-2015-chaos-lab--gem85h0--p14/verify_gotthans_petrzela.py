#!/usr/bin/env python3
"""Benettin maximal Lyapunov exponent verifier for P14 Gotthans-Petrzela (2015) circle-of-equilibria system."""
import math

def deriv(s, a=3.0, b=2.2, r=1.0):
    x, y, z = s
    return (z, -z * (a * y + b * y * y + x * z), x * x + y * y - r * r)

def rk4_step(s, dt, a, b, r):
    k1 = deriv(s, a, b, r)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], a, b, r)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], a, b, r)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], a, b, r)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def main():
    dt = 0.005
    presets = (
        (3.0, 2.2, 1.0, (0.1, 0.1, 0.1)),
        (3.2, 2.2, 1.0, (0.1, 0.1, 0.1)),
        (3.0, 2.1, 1.0, (0.0, 0.5, 0.1)),
    )
    for a, b, r, s0 in presets:
        s = list(s0)
        for _ in range(5000):
            s = rk4_step(s, dt, a, b, r)
        eps = 1e-7
        sp = [s[0] + eps, s[1], s[2]]
        lsum, maxr = 0.0, 0.0
        for _ in range(30000):
            s = rk4_step(s, dt, a, b, r)
            sp = rk4_step(sp, dt, a, b, r)
            d = math.sqrt(sum((sp[i] - s[i]) ** 2 for i in range(3)))
            assert math.isfinite(d) and d > 0.0, f"Diverged at (a={a}, b={b}, r={r})"
            lsum += math.log(d / eps)
            sp = [s[i] + (sp[i] - s[i]) * (eps / d) for i in range(3)]
            maxr = max(maxr, math.sqrt(sum(v * v for v in s)))
        lam1 = lsum / (30000 * dt)
        assert lam1 > 0.01 and maxr < 10.0, f"Unexpected lam1={lam1}, maxr={maxr}"
        print(f"Gotthans-Petrzela (a={a}, b={b}, r={r}, s0={s0}): lambda1={lam1:+.5f}, maxR={maxr:.3f}")

if __name__ == "__main__":
    main()

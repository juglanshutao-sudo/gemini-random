#!/usr/bin/env python3
"""Benettin maximal Lyapunov exponent verifier for P09 Sprott Case N (1994)."""
import math

def deriv(s, a=2.0):
    x, y, z = s
    return [-a * y, x + z * z, 1.0 + y - 2.0 * z]

def rk4(s, dt, a):
    k1 = deriv(s, a)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], a)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], a)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], a)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def lyapunov(a, dt=0.01, warmup=4000, steps=12000):
    s = [0.1, 0.1, 0.1]
    for _ in range(warmup):
        s = rk4(s, dt, a)
    eps = 1e-7
    sp = [s[0] + eps, s[1], s[2]]
    ls = max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, a)
        sp = rk4(sp, dt, a)
        max_r = max(max_r, math.sqrt(sum(c * c for c in s)))
        dx = [sp[i] - s[i] for i in range(3)]
        d = math.sqrt(sum(c * c for c in dx))
        if not math.isfinite(d) or d <= 1e-15:
            sp = [s[0] + eps, s[1], s[2]]
            continue
        ls += math.log(d / eps)
        sp = [s[i] + dx[i] * (eps / d) for i in range(3)]
    return ls / (steps * dt), max_r

if __name__ == "__main__":
    for a in (1.95, 2.0, 2.05):
        l1, mr = lyapunov(a)
        assert l1 > 0.01 and mr < 60.0, f"Failed chaos check for a={a}: l1={l1}, maxR={mr}"
        print(f"Sprott-N a={a:.2f}: lambda1={l1:+.5f}, maxR={mr:.3f}")

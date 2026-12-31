#!/usr/bin/env python3
"""Chen 4D Hyperchaotic System (Li, Tang & Chen 2005) RK4 + Benettin Maximal Lyapunov Verifier."""
import math

def deriv(s, a=35.0, b=3.0, c=12.0, d=7.0, r=0.5):
    x, y, z, w = s
    return (a * (y - x) + w, d * x - x * z + c * y, x * y - b * z, y * z + r * w)

def rk4_step(s, dt, r):
    k1 = deriv(s, r=r)
    k2 = deriv(tuple(s[i] + 0.5 * dt * k1[i] for i in range(4)), r=r)
    k3 = deriv(tuple(s[i] + 0.5 * dt * k2[i] for i in range(4)), r=r)
    k4 = deriv(tuple(s[i] + dt * k3[i] for i in range(4)), r=r)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(4))

def lyapunov_max(r=0.5, dt=0.005, steps=12000, trans=2000):
    s = (1.0, 1.0, 1.0, 1.0)
    for _ in range(trans):
        s = rk4_step(s, dt, r)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2], s[3])
    acc = 0.0
    max_rad = 0.0
    for _ in range(steps):
        s = rk4_step(s, dt, r)
        sp = rk4_step(sp, dt, r)
        max_rad = max(max_rad, math.sqrt(sum(v * v for v in s)))
        dist = math.sqrt(sum((sp[i] - s[i]) ** 2 for i in range(4)))
        acc += math.log(dist / eps)
        sp = tuple(s[i] + (sp[i] - s[i]) * (eps / dist) for i in range(4))
    return acc / (steps * dt), max_rad

if __name__ == "__main__":
    for r in (0.3, 0.5, 0.7):
        lam, rad = lyapunov_max(r=r)
        print(f"Chen-4D r={r}: lambda1={lam:+.5f}, maxR={rad:.3f}")
        assert lam > 0.1 and rad < 200.0

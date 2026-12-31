#!/usr/bin/env python3
"""P09: Lorenz-Stenflo (1996) 4D Acoustic-Gravity Wave Chaotic System RK4 + Benettin Lyapunov verifier."""
import math

def deriv(s, a=1.0, b=0.7, c=26.0, d=1.5):
    x, y, z, w = s
    return [a * (y - x) + d * w, c * x - x * z - y, x * y - b * z, -x - a * w]

def rk4_step(s, dt, a, b, c, d):
    k1 = deriv(s, a, b, c, d)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(4)], a, b, c, d)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(4)], a, b, c, d)
    k4 = deriv([s[i] + dt * k3[i] for i in range(4)], a, b, c, d)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(4)]

def benettin_lyapunov(c, a=1.0, b=0.7, d=1.5, dt=0.01, warmup=2000, steps=12000):
    s = [1.0, 1.0, 1.0, 1.0]
    for _ in range(warmup):
        s = rk4_step(s, dt, a, b, c, d)
    eps = 1e-7
    sp = [s[0] + eps, s[1], s[2], s[3]]
    lsum = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4_step(s, dt, a, b, c, d)
        sp = rk4_step(sp, dt, a, b, c, d)
        max_r = max(max_r, math.sqrt(sum(v * v for v in s)))
        dist = math.sqrt(sum((sp[i] - s[i]) ** 2 for i in range(4)))
        lsum += math.log(dist / eps)
        sp = [s[i] + (sp[i] - s[i]) * (eps / dist) for i in range(4)]
    return lsum / (steps * dt), max_r

if __name__ == "__main__":
    for c in (24.0, 26.0, 30.0):
        lam, mr = benettin_lyapunov(c)
        print(f"Lorenz-Stenflo c={c}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.05 and mr < 200.0
    print("LORENZ-STENFLO VERIFIER PASS")

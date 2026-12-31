#!/usr/bin/env python3
"""P14: Sprott Case I (1994) Minimal 5-Term Chaotic Flow RK4 + Benettin Lyapunov verifier."""
import math

def deriv(s, a=0.2):
    x, y, z = s
    return [-a * y, x + z, x + y * y - z]

def rk4_step(s, dt, a):
    k1 = deriv(s, a)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], a)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], a)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], a)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def benettin_lyapunov(a=0.2, dt=0.02, warmup=2000, steps=14000):
    s = [0.1, 0.1, 0.1]
    for _ in range(warmup):
        s = rk4_step(s, dt, a)
    eps = 1e-7
    sp = [s[0] + eps, s[1], s[2]]
    lsum = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4_step(s, dt, a)
        sp = rk4_step(sp, dt, a)
        max_r = max(max_r, math.sqrt(sum(v * v for v in s)))
        dist = math.sqrt(sum((sp[i] - s[i]) ** 2 for i in range(3)))
        lsum += math.log(dist / eps)
        sp = [s[i] + (sp[i] - s[i]) * (eps / dist) for i in range(3)]
    return lsum / (steps * dt), max_r

if __name__ == "__main__":
    for a in (0.19, 0.20, 0.22):
        lam, mr = benettin_lyapunov(a)
        print(f"Sprott Case I a={a}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.005 and mr < 50.0
    print("SPROTT CASE I VERIFIER PASS")

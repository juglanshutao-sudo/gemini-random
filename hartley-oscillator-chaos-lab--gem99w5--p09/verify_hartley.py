#!/usr/bin/env python3
"""P09 Verifier: Hartley-Derived Piecewise-Linear Chaotic Oscillator (Elwakil & Kennedy 2000)."""
import math

def rhs(s, a):
    x, y, z = s
    g = 10.0 * max(0.0, x - 1.0)
    return [y - z, -x + a * y, g - z]

def rk4(s, a, dt):
    k1 = rhs(s, a)
    k2 = rhs([s[i] + 0.5 * dt * k1[i] for i in range(3)], a)
    k3 = rhs([s[i] + 0.5 * dt * k2[i] for i in range(3)], a)
    k4 = rhs([s[i] + dt * k3[i] for i in range(3)], a)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def lyapunov(a, dt=0.01, warm=3000, steps=15000):
    s = [0.2, 0.1, 0.1]
    for _ in range(warm):
        s = rk4(s, a, dt)
    eps = 1e-7
    sp = [s[0] + eps, s[1], s[2]]
    acc, maxr = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, a, dt)
        sp = rk4(sp, a, dt)
        r = math.sqrt(sum(v * v for v in s))
        if r > maxr: maxr = r
        d = math.sqrt(sum((sp[i] - s[i]) ** 2 for i in range(3)))
        acc += math.log(d / eps)
        sp = [s[i] + (sp[i] - s[i]) * (eps / d) for i in range(3)]
    return acc / (steps * dt), maxr

if __name__ == "__main__":
    for a in (0.42, 0.45, 0.40):
        l1, mr = lyapunov(a)
        assert l1 > 0.05 and mr < 20.0, f"Unexpected regime a={a}: l1={l1}, mr={mr}"
        print(f"HARTLEY a={a:.2f}: lambda1={l1:+.5f}, maxR={mr:.3f}")
    print("HARTLEY VERIFIER PASS")

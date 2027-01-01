#!/usr/bin/env python3
"""P09: Molaie-type Single Stable Equilibrium Hidden Chaotic Flow Benettin Lyapunov Verifier."""
import math


def rhs(s, a=3.0, c=0.05):
    x, y, z = s
    return [y, -x + y * z, -z - a * x * y - 0.5 * x * z - c]


def rk4(s, dt, a, c):
    k1 = rhs(s, a, c)
    k2 = rhs([s[i] + 0.5 * dt * k1[i] for i in range(3)], a, c)
    k3 = rhs([s[i] + 0.5 * dt * k2[i] for i in range(3)], a, c)
    k4 = rhs([s[i] + dt * k3[i] for i in range(3)], a, c)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]


def benettin_lyap(c, a=3.0, dt=0.01, warm=4000, steps=15000):
    s = [0.5, 0.5, 0.5]
    for _ in range(warm):
        s = rk4(s, dt, a, c)
    eps = 1e-6
    s2 = [s[0] + eps, s[1], s[2]]
    acc = 0.0
    mr = 0.0
    for _ in range(steps):
        s = rk4(s, dt, a, c)
        s2 = rk4(s2, dt, a, c)
        r = math.sqrt(s[0] ** 2 + s[1] ** 2 + s[2] ** 2)
        if r > mr:
            mr = r
        dx, dy, dz = s2[0] - s[0], s2[1] - s[1], s2[2] - s[2]
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        acc += math.log(d / eps)
        s2 = [s[0] + dx * eps / d, s[1] + dy * eps / d, s[2] + dz * eps / d]
    return acc / (steps * dt), mr


if __name__ == "__main__":
    for c in (0.05, 0.08, 0.12):
        lam, mr = benettin_lyap(c)
        print(f"Molaie-type c={c:.2f}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.05 and mr < 25.0, f"Unexpected regime at c={c}: lam={lam}, maxR={mr}"
    print("MOLAIE HIDDEN CHAOS VERIFY PASS")

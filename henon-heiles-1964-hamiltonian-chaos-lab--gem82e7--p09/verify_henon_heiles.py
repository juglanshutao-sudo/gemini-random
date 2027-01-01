#!/usr/bin/env python3
"""RK4 + Benettin Lyapunov & energy-conservation verifier for Hénon-Heiles (1964) Hamiltonian."""
import math


def H(x, y, px, py):
    return 0.5 * (px * px + py * py + x * x + y * y) + x * x * y - (y ** 3) / 3.0


def deriv(s):
    x, y, px, py = s
    return (px, py, -x - 2.0 * x * y, -y - x * x + y * y)


def rk4_step(s, dt):
    k1 = deriv(s)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(4)])
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(4)])
    k4 = deriv([s[i] + dt * k3[i] for i in range(4)])
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(4)]


def analyze(E, y0, py0, dt=0.02, steps=12000):
    x0 = 0.0
    v = 0.5 * (x0 * x0 + y0 * y0) + x0 * x0 * y0 - (y0 ** 3) / 3.0
    px0 = math.sqrt(max(0.0, 2.0 * (E - v) - py0 * py0))
    s = [x0, y0, px0, py0]
    e0 = H(*s)
    eps = 1e-7
    sp = [x0 + eps, y0, px0, py0]
    lyap_sum = 0.0
    max_de = 0.0
    for step in range(steps):
        s = rk4_step(s, dt)
        sp = rk4_step(sp, dt)
        max_de = max(max_de, abs(H(*s) - e0))
        if (step + 1) % 20 == 0:
            dist = math.sqrt(sum((sp[i] - s[i]) ** 2 for i in range(4)))
            if step >= 1000 and dist > 0:
                lyap_sum += math.log(dist / eps)
            scale = eps / dist if dist > 0 else 1.0
            sp = [s[i] + (sp[i] - s[i]) * scale for i in range(4)]
    lam1 = lyap_sum / ((steps - 1000) * dt)
    return lam1, max_de


if __name__ == "__main__":
    for label, E, y0, py0 in [
        ("E=1/12 (regular)", 1.0 / 12.0, 0.1, 0.1),
        ("E=1/8  (mixed)",   1.0 / 8.0,  -0.15, 0.0),
        ("E=1/6  (chaotic)", 1.0 / 6.0 - 1e-4, -0.2, 0.0),
    ]:
        l1, de = analyze(E, y0, py0)
        print(f"HENON-HEILES {label}: lambda1={l1:+.5f}, max|dH|={de:.2e}")
        assert de < 1e-6, f"Energy drift too high: {de}"

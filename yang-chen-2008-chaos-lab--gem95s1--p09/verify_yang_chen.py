#!/usr/bin/env python3
"""Verify Yang-Chen (2008) generalized Lorenz chaotic system (V3)."""
import math


def deriv(s, a, b, c):
    x, y, z = s
    return (a * (y - x), c * x - x * z, x * y - b * z)


def rk4_step(s, dt, a, b, c):
    k1 = deriv(s, a, b, c)
    k2 = deriv((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), a, b, c)
    k3 = deriv((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), a, b, c)
    k4 = deriv((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), a, b, c)
    return (
        s[0] + dt*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0])/6.0,
        s[1] + dt*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1])/6.0,
        s[2] + dt*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2])/6.0,
    )


def benettin_lyapunov(a, b, c, dt=0.005, warm=2000, steps=12000):
    s1 = (0.1, 0.2, 0.3)
    for _ in range(warm):
        s1 = rk4_step(s1, dt, a, b, c)
    eps = 1e-7
    s2 = (s1[0] + eps, s1[1], s1[2])
    lyap_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        s1 = rk4_step(s1, dt, a, b, c)
        s2 = rk4_step(s2, dt, a, b, c)
        r = math.sqrt(s1[0]**2 + s1[1]**2 + s1[2]**2)
        if r > max_r:
            max_r = r
        dx, dy, dz = s2[0]-s1[0], s2[1]-s1[1], s2[2]-s1[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        if d <= 1e-18:
            s2 = (s1[0] + eps, s1[1], s1[2])
            continue
        lyap_sum += math.log(d / eps)
        scale = eps / d
        s2 = (s1[0] + dx*scale, s1[1] + dy*scale, s1[2] + dz*scale)
    return lyap_sum / (steps * dt), max_r


def main():
    presets = [
        ("Classic Chaotic (c=20)", 10.0, 8.0/3.0, 20.0),
        ("Lower Scroll (c=18)", 10.0, 8.0/3.0, 18.0),
        ("High Energy (c=24)", 10.0, 8.0/3.0, 24.0),
    ]
    for name, a, b, c in presets:
        lam1, max_r = benettin_lyapunov(a, b, c)
        div = -(a + b)
        print(f"{name}: a={a:.2f}, b={b:.4f}, c={c:.2f} | lambda1={lam1:+.5f}, div={div:.4f}, maxR={max_r:.3f}")
        assert lam1 > 0.2, f"Expected chaotic lambda1 > 0.2, got {lam1}"
        assert 10.0 < max_r < 120.0, f"Attractor unbounded or collapsed: maxR={max_r}"
        assert div < 0, f"Expected dissipative flow (div < 0), got {div}"
    print("YANG_CHEN_2008_VERIFIED: ALL_3_PRESETS_CHAOTIC_AND_BOUNDED")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Verify Qi (2008) 4D cubic cross-product chaotic/hyperchaotic system (V3)."""
import math


def deriv(s, a, b, c, d):
    x, y, z, w = s
    return (
        a * (y - x) + y * z * w,
        b * (x + y) - x * z * w,
        -c * z + x * y * w,
        -d * w + x * y * z,
    )


def rk4_step(s, dt, a, b, c, d):
    k1 = deriv(s, a, b, c, d)
    k2 = deriv(tuple(s[i] + 0.5*dt*k1[i] for i in range(4)), a, b, c, d)
    k3 = deriv(tuple(s[i] + 0.5*dt*k2[i] for i in range(4)), a, b, c, d)
    k4 = deriv(tuple(s[i] + dt*k3[i] for i in range(4)), a, b, c, d)
    return tuple(s[i] + dt*(k1[i] + 2*k2[i] + 2*k3[i] + k4[i])/6.0 for i in range(4))


def benettin_lyapunov(a, b, c, d, dt=0.001, warm=3000, steps=15000):
    s1 = (1.0, 2.0, 3.0, 4.0)
    for _ in range(warm):
        s1 = rk4_step(s1, dt, a, b, c, d)
    eps = 1e-7
    s2 = (s1[0] + eps, s1[1], s1[2], s1[3])
    lyap_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        s1 = rk4_step(s1, dt, a, b, c, d)
        s2 = rk4_step(s2, dt, a, b, c, d)
        r = math.sqrt(sum(v*v for v in s1))
        if r > max_r:
            max_r = r
        diff = [s2[i] - s1[i] for i in range(4)]
        dist = math.sqrt(sum(v*v for v in diff))
        if dist <= 1e-18:
            s2 = (s1[0] + eps, s1[1], s1[2], s1[3])
            continue
        lyap_sum += math.log(dist / eps)
        scale = eps / dist
        s2 = tuple(s1[i] + diff[i]*scale for i in range(4))
    return lyap_sum / (steps * dt), max_r


def main():
    # Note: Benettin 1-vector renormalization verifies largest exponent lambda1 > 1.0 (strong 4D chaos);
    # full hyperchaos (lambda2 > 0) requires Gram-Schmidt multi-vector spectrum and specific parameter windows.
    presets = [
        ("Strong 4D Chaos (b=24)", 50.0, 24.0, 13.0, 8.0),
        ("Moderate Wing (b=20)", 50.0, 20.0, 13.0, 8.0),
        ("Mid-Regime (b=22)", 50.0, 22.0, 13.0, 8.0),
    ]
    for name, a, b, c, d in presets:
        lam1, max_r = benettin_lyapunov(a, b, c, d)
        div = -a + b - c - d
        print(f"{name}: a={a}, b={b}, c={c}, d={d} | lambda1={lam1:+.5f}, div={div:.2f}, maxR={max_r:.3f}")
        assert lam1 > 1.0, f"Expected strong chaos lambda1 > 1.0, got {lam1}"
        assert 5.0 < max_r < 120.0, f"Attractor unbounded: maxR={max_r}"
        assert div < 0, f"Expected dissipative flow (div < 0), got {div}"
    print("QI_4D_CHAOS_2008_VERIFIED: ALL_3_PRESETS_STRONG_4D_CHAOTIC_AND_BOUNDED")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Numerical verification for P09: Driven Duffing Oscillator RK4, Poincare clusters across all 4 presets & Lyapunov divergence."""
import json, math

def rk4_step(x, v, t, dt, delta, gamma, omega):
    def acc(xx, vv, tt):
        return -delta * vv + xx - xx ** 3 + gamma * math.cos(omega * tt)
    k1x, k1v = v, acc(x, v, t)
    k2x, k2v = v + 0.5 * dt * k1v, acc(x + 0.5 * dt * k1x, v + 0.5 * dt * k1v, t + 0.5 * dt)
    k3x, k3v = v + 0.5 * dt * k2v, acc(x + 0.5 * dt * k2x, v + 0.5 * dt * k2v, t + 0.5 * dt)
    k4x, k4v = v + dt * k3v, acc(x + dt * k3x, v + dt * k3v, t + dt)
    return (
        x + (dt / 6.0) * (k1x + 2 * k2x + 2 * k3x + k4x),
        v + (dt / 6.0) * (k1v + 2 * k2v + 2 * k3v + k4v),
    )

def poincare_clusters(gamma, delta=0.30, omega=1.2, warmup=80, cycles=200, steps=64):
    T = 2.0 * math.pi / omega
    dt = T / steps
    x, v, t = 0.1, 0.0, 0.0
    pts = []
    for cyc in range(warmup + cycles):
        for _ in range(steps):
            x, v = rk4_step(x, v, t, dt, delta, gamma, omega)
            t += dt
        if cyc >= warmup:
            pts.append((x, v))
    clusters = []
    for px, pv in pts[-80:]:
        if not any(math.hypot(px - cx, pv - cv) < 0.03 for cx, cv in clusters):
            clusters.append((px, pv))
    return len(clusters)

def main():
    c1 = poincare_clusters(0.20)
    c2 = poincare_clusters(0.28)
    c4 = poincare_clusters(0.29)
    cc = poincare_clusters(0.50)
    assert c1 == 1, f"Expected Period-1, got {c1}"
    assert c2 == 2, f"Expected Period-2, got {c2}"
    assert c4 == 4, f"Expected Period-4, got {c4}"
    assert cc > 10, f"Expected Chaos (>10 clusters), got {cc}"
    T = 2.0 * math.pi / 1.2
    dt = T / 64
    x1, v1, x2, v2, t = 0.1, 0.0, 0.1 + 1e-6, 0.0, 0.0
    max_div = 0.0
    for _ in range(60 * 64):
        x1, v1 = rk4_step(x1, v1, t, dt, 0.30, 0.50, 1.2)
        x2, v2 = rk4_step(x2, v2, t, dt, 0.30, 0.50, 1.2)
        t += dt
        max_div = max(max_div, math.hypot(x1 - x2, v1 - v2))
    assert max_div > 0.5, f"Chaos divergence too small: {max_div}"
    print(json.dumps({"status": "PASS", "clusters": {"p1": c1, "p2": c2, "p4": c4, "chaos": cc}, "chaos_max_divergence": round(max_div, 4)}, indent=2))

if __name__ == "__main__":
    main()

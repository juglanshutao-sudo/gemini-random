#!/usr/bin/env python3
"""RK4 & Benettin Lyapunov verifier for Lorenz-96 (N=5) ring-coupled system."""
import math

def lorenz96_rhs(x, F):
    n = len(x)
    return [(x[(i + 1) % n] - x[(i - 2) % n]) * x[(i - 1) % n] - x[i] + F for i in range(n)]

def rk4_step(x, F, dt):
    k1 = lorenz96_rhs(x, F)
    k2 = lorenz96_rhs([x[i] + 0.5 * dt * k1[i] for i in range(len(x))], F)
    k3 = lorenz96_rhs([x[i] + 0.5 * dt * k2[i] for i in range(len(x))], F)
    k4 = lorenz96_rhs([x[i] + dt * k3[i] for i in range(len(x))], F)
    return [x[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(len(x))]

def lyapunov_max(F, n=5, dt=0.01, warmup=2000, steps=12000):
    x = [F + 0.01 * (i == 0) for i in range(n)]
    for _ in range(warmup):
        x = rk4_step(x, F, dt)
    eps = 1e-7
    y = list(x); y[0] += eps
    s = 0.0
    max_r = 0.0
    for _ in range(steps):
        x = rk4_step(x, F, dt)
        y = rk4_step(y, F, dt)
        r = math.sqrt(sum(v * v for v in x))
        if r > max_r: max_r = r
        d = math.sqrt(sum((y[i] - x[i]) ** 2 for i in range(n)))
        s += math.log(d / eps)
        scale = eps / d
        y = [x[i] + (y[i] - x[i]) * scale for i in range(n)]
    return s / (steps * dt), max_r

if __name__ == "__main__":
    lam6, mr6 = lyapunov_max(6.0)
    print(f"F= 6.0 (periodic): lambda1={lam6:+.5f}, maxR={mr6:.3f}")
    assert abs(lam6) < 0.05 and mr6 < 50.0
    for F in (8.0, 10.0, 12.0):
        lam, mr = lyapunov_max(F)
        print(f"F={F:4.1f} (chaotic):  lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.15 and mr < 100.0
    print("OK: Lorenz-96 N=5 periodic (F=6) and chaotic (F=8,10,12) regimes verified.")

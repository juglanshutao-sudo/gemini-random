#!/usr/bin/env python3
"""RK4 & Benettin Lyapunov verifier for Ueda (1979) forced oscillator: x'' + k x' + x^3 = B cos(t)."""
import math

def rhs(s, t, k, B):
    x, v = s
    return (v, -k * v - x * x * x + B * math.cos(t))

def rk4(s, t, dt, k, B):
    k1 = rhs(s, t, k, B)
    k2 = rhs((s[0] + 0.5*dt*k1[0], s[1] + 0.5*dt*k1[1]), t + 0.5*dt, k, B)
    k3 = rhs((s[0] + 0.5*dt*k2[0], s[1] + 0.5*dt*k2[1]), t + 0.5*dt, k, B)
    k4 = rhs((s[0] + dt*k3[0], s[1] + dt*k3[1]), t + dt, k, B)
    return (s[0] + dt/6*(k1[0]+2*k2[0]+2*k3[0]+k4[0]), s[1] + dt/6*(k1[1]+2*k2[1]+2*k3[1]+k4[1]))

def lyapunov_ueda(k=0.05, B=7.5, dt=0.01, warmup=3000, steps=15000):
    s = (2.5, 0.0)
    t = 0.0
    for _ in range(warmup):
        s = rk4(s, t, dt, k, B); t += dt
    eps = 1e-7
    p = (s[0] + eps, s[1])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, t, dt, k, B)
        p = rk4(p, t, dt, k, B)
        t += dt
        r = math.hypot(s[0], s[1])
        if r > max_r: max_r = r
        d = math.hypot(p[0] - s[0], p[1] - s[1])
        acc += math.log(d / eps)
        sc = eps / d
        p = (s[0] + (p[0] - s[0]) * sc, s[1] + (p[1] - s[1]) * sc)
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    for B in (6.5, 7.5):
        lam, mr = lyapunov_ueda(0.05, B)
        print(f"k=0.05 B={B:.1f} (chaotic):  lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.05 and mr < 30.0
    lam_p, mr_p = lyapunov_ueda(0.05, 8.5)
    print(f"k=0.05 B=8.5 (periodic): lambda1={lam_p:+.5f}, maxR={mr_p:.3f}")
    assert abs(lam_p) < 0.05 and mr_p < 30.0
    print("OK: Ueda oscillator chaotic bands (B=6.5, 7.5) and periodic window (B=8.5) verified.")

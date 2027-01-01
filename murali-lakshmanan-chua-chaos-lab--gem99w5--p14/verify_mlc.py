#!/usr/bin/env python3
"""P14 Verifier: Murali-Lakshmanan-Chua (MLC, 1994) Forced Non-Autonomous Chaotic Circuit."""
import math

A, B, BETA, NU, OMEGA = -1.02, -0.55, 1.0, 0.015, 0.75

def rhs(s, f_amp):
    x, y, t = s
    h = B * x + 0.5 * (A - B) * (abs(x + 1.0) - abs(x - 1.0))
    return [y - h, -BETA * x - BETA * (1.0 + NU) * y + f_amp * math.sin(OMEGA * t), 1.0]

def rk4(s, f_amp, dt):
    k1 = rhs(s, f_amp)
    k2 = rhs([s[i] + 0.5 * dt * k1[i] for i in range(3)], f_amp)
    k3 = rhs([s[i] + 0.5 * dt * k2[i] for i in range(3)], f_amp)
    k4 = rhs([s[i] + dt * k3[i] for i in range(3)], f_amp)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def lyapunov(f_amp, dt=0.01, warm=4000, steps=20000):
    s = [0.1, 0.1, 0.0]
    for _ in range(warm):
        s = rk4(s, f_amp, dt)
    eps = 1e-7
    sp = [s[0] + eps, s[1], s[2]]
    acc, maxr = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, f_amp, dt)
        sp = rk4(sp, f_amp, dt)
        r = math.hypot(s[0], s[1])
        if r > maxr: maxr = r
        d = math.hypot(sp[0] - s[0], sp[1] - s[1])
        acc += math.log(d / eps)
        sp = [s[0] + (sp[0] - s[0]) * (eps / d), s[1] + (sp[1] - s[1]) * (eps / d), s[2]]
    return acc / (steps * dt), maxr

if __name__ == "__main__":
    for fa in (0.10, 0.13, 0.15):
        l1, mr = lyapunov(fa)
        assert l1 > 0.02 and mr < 10.0, f"Unexpected MLC regime f={fa}: l1={l1}, mr={mr}"
        print(f"MLC f={fa:.2f}: lambda1={l1:+.5f}, maxR={mr:.3f}")
    print("MLC VERIFIER PASS")

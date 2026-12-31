#!/usr/bin/env python3
"""Benettin RK4 maximal Lyapunov verifier for Lorenz-84 (1984) atmospheric circulation model."""
import math

def deriv(s, F, G=1.0, a=0.25, b=4.0):
    x, y, z = s
    return (-y*y - z*z - a*x + a*F, x*y - b*x*z - y + G, b*x*y + x*z - z)

def rk4(s, dt, F):
    k1 = deriv(s, F)
    k2 = deriv(tuple(s[i] + 0.5*dt*k1[i] for i in range(3)), F)
    k3 = deriv(tuple(s[i] + 0.5*dt*k2[i] for i in range(3)), F)
    k4 = deriv(tuple(s[i] + dt*k3[i] for i in range(3)), F)
    return tuple(s[i] + (dt/6.0)*(k1[i] + 2*k2[i] + 2*k3[i] + k4[i]) for i in range(3))

def lyap_l84(F=8.0, dt=0.01, warmup=4000, steps=16000):
    s = (1.0, 0.5, 0.5)
    for _ in range(warmup):
        s = rk4(s, dt, F)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4(s, dt, F)
        sp = rk4(sp, dt, F)
        max_r = max(max_r, math.sqrt(sum(c*c for c in s)))
        d = math.sqrt(sum((sp[i] - s[i])**2 for i in range(3)))
        if d == 0.0:
            sp = (s[0] + eps, s[1], s[2])
            continue
        acc += math.log(d / eps)
        sp = tuple(s[i] + eps*(sp[i] - s[i])/d for i in range(3))
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    for F in (7.8, 8.0, 8.5):
        lam, mr = lyap_l84(F)
        print(f"Lorenz-84 F={F}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.05 and mr < 20.0

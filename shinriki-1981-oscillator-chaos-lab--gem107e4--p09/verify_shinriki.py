#!/usr/bin/env python3
"""P09: Shinriki-Yamamoto-Mori (1981) Modified Autonomous Oscillator Chaos & Lyapunov Verifier."""
import math, sys

def shinriki_deriv(s, mu=2.30, beta=14.0, gamma=0.1, a=0.1, b=1.0):
    x, y, z = s
    # Cubic smooth diode characteristic f(u) = a*u + b*u^3 (u = x - y)
    u = x - y
    f = a * u + b * u * u * u
    dx = mu * x - f
    dy = f - z
    dz = beta * y - gamma * z
    return (dx, dy, dz)

def rk4_step(s, dt, mu):
    k1 = shinriki_deriv(s, mu)
    k2 = shinriki_deriv(tuple(s[i] + 0.5*dt*k1[i] for i in range(3)), mu)
    k3 = shinriki_deriv(tuple(s[i] + 0.5*dt*k2[i] for i in range(3)), mu)
    k4 = shinriki_deriv(tuple(s[i] + dt*k3[i] for i in range(3)), mu)
    return tuple(s[i] + (dt/6.0)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(3))

def benettin_lyap(mu, dt=0.01, warmup=4000, steps=18000):
    s = (0.1, 0.0, 0.0)
    for _ in range(warmup):
        s = rk4_step(s, dt, mu)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    lsum, maxr = 0.0, 0.0
    for _ in range(steps):
        s = rk4_step(s, dt, mu)
        sp = rk4_step(sp, dt, mu)
        maxr = max(maxr, math.sqrt(s[0]**2 + s[1]**2 + s[2]**2))
        d = math.sqrt(sum((sp[i] - s[i])**2 for i in range(3)))
        if d <= 0.0: raise RuntimeError('Zero separation in Benettin loop')
        lsum += math.log(d / eps)
        sp = tuple(s[i] + (sp[i] - s[i]) * (eps / d) for i in range(3))
    return lsum / (steps * dt), maxr

if __name__ == "__main__":
    for mu in (2.25, 2.30, 2.35):
        l1, mr = benettin_lyap(mu)
        print(f"Shinriki mu={mu}: lambda1={l1:+.5f}, maxR={mr:.3f}")
        if not (l1 > 0.01 and mr < 50.0):
            sys.exit(1)

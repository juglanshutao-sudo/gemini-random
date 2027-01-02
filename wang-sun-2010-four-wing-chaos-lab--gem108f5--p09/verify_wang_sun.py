#!/usr/bin/env python3
"""Wang-Sun (2010) 4-Wing Chaos System RK4 & Benettin Largest Lyapunov Exponent Verifier.
dx/dt = a*x + c*y*z
dy/dt = b*x + d*y - x*z
dz/dt = e*z - x*y
Canonical parameters: a=0.2, b=-0.01, c=1.0, d=-0.4, e=-1.0
"""
import math

def f(s, a=0.2, b=-0.01, c=1.0, d=-0.4, e=-1.0):
    x, y, z = s
    return (a * x + c * y * z, b * x + d * y - x * z, e * z - x * y)

def rk4(s, dt, params):
    k1 = f(s, *params)
    k2 = f((s[0] + 0.5*dt*k1[0], s[1] + 0.5*dt*k1[1], s[2] + 0.5*dt*k1[2]), *params)
    k3 = f((s[0] + 0.5*dt*k2[0], s[1] + 0.5*dt*k2[1], s[2] + 0.5*dt*k2[2]), *params)
    k4 = f((s[0] + dt*k3[0], s[1] + dt*k3[1], s[2] + dt*k3[2]), *params)
    return (
        s[0] + (dt/6.0)*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0]),
        s[1] + (dt/6.0)*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1]),
        s[2] + (dt/6.0)*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2]),
    )

def benettin_lyap(a, dt=0.02, warmup=4000, steps=16000):
    params = (a, -0.01, 1.0, -0.4, -1.0)
    s = (0.1, 0.1, 0.1)
    for _ in range(warmup):
        s = rk4(s, dt, params)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    lsum, maxr = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, dt, params)
        sp = rk4(sp, dt, params)
        maxr = max(maxr, math.sqrt(s[0]**2 + s[1]**2 + s[2]**2))
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        lsum += math.log(dist / eps)
        scale = eps / dist
        sp = (s[0] + dx*scale, s[1] + dy*scale, s[2] + dz*scale)
    return lsum / (steps * dt), maxr

if __name__ == "__main__":
    for a in (0.18, 0.20, 0.22):
        lam, mr = benettin_lyap(a)
        print(f"Wang-Sun a={a:.2f}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.01 and mr < 50.0

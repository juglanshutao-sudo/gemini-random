#!/usr/bin/env python3
"""RK4 boundedness & Lyapunov exponent verification for Lu (2002) attractor."""
import math, sys

def rk4(x, y, z, a, b, c, dt):
    def f(u, v, w):
        return (a*(v - u), -u*w + c*v, u*v - b*w)
    k1 = f(x, y, z)
    k2 = f(x+0.5*dt*k1[0], y+0.5*dt*k1[1], z+0.5*dt*k1[2])
    k3 = f(x+0.5*dt*k2[0], y+0.5*dt*k2[1], z+0.5*dt*k2[2])
    k4 = f(x+dt*k3[0], y+dt*k3[1], z+dt*k3[2])
    return (
        x + (dt/6)*(k1[0]+2*k2[0]+2*k3[0]+k4[0]),
        y + (dt/6)*(k1[1]+2*k2[1]+2*k3[1]+k4[1]),
        z + (dt/6)*(k1[2]+2*k2[2]+2*k3[2]+k4[2]),
    )

def verify(a, b, c, dt=0.002):
    s = (0.1, 0.3, -0.6)
    for _ in range(4000):
        s = rk4(*s, a, b, c, dt)
    eps = 1e-6
    p = (s[0] + eps, s[1], s[2])
    lyap_sum = 0.0
    r_max = 0.0
    N = 40000
    for i in range(N):
        s = rk4(*s, a, b, c, dt)
        p = rk4(*p, a, b, c, dt)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        assert math.isfinite(r) and r < 150.0, f"Unbounded at c={c}, r={r}"
        r_max = max(r_max, r)
        if (i + 1) % 10 == 0:
            d = math.sqrt((p[0]-s[0])**2 + (p[1]-s[1])**2 + (p[2]-s[2])**2) or eps
            lyap_sum += math.log(d / eps)
            sc = eps / d
            p = (s[0]+(p[0]-s[0])*sc, s[1]+(p[1]-s[1])*sc, s[2]+(p[2]-s[2])*sc)
    return r_max, lyap_sum / (N * dt)

if __name__ == "__main__":
    for c in (14.0, 20.0, 28.0):
        rm, l1 = verify(36.0, 3.0, c)
        print(f"[PASS] Lu 2002 (a=36,b=3,c={c:.1f}): div={-36+c-3:.1f}, R_max={rm:.2f}, lambda1={l1:.3f}")
    _, l_canon = verify(36.0, 3.0, 20.0)
    assert l_canon > 0.5, f"Expected positive Lyapunov at c=20, got {l_canon}"
    sys.exit(0)

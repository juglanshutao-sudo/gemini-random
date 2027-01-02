#!/usr/bin/env python3
"""P14: Li-Tang-Chen (2005) 4D Hyperchaotic Chen System Lyapunov Spectrum Verifier (QR/GS)."""
import math, sys

def deriv(s, r=0.3, a=35.0, b=3.0, c=12.0, d=7.0):
    x, y, z, w = s
    return (a*(y - x) + w, d*x - x*z + c*y, x*y - b*z, y*z + r*w)

def rk4(s, dt, r):
    k1 = deriv(s, r)
    k2 = deriv(tuple(s[i]+0.5*dt*k1[i] for i in range(4)), r)
    k3 = deriv(tuple(s[i]+0.5*dt*k2[i] for i in range(4)), r)
    k4 = deriv(tuple(s[i]+dt*k3[i] for i in range(4)), r)
    return tuple(s[i] + (dt/6.0)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(4))

def lyap_top2(r, dt=0.002, warmup=5000, steps=15000):
    s = (1.0, 1.0, 1.0, 1.0)
    for _ in range(warmup):
        s = rk4(s, dt, r)
    eps = 1e-6
    v1 = [1.0, 0.0, 0.0, 0.0]
    v2 = [0.0, 1.0, 0.0, 0.0]
    s1 = s2 = maxr = 0.0
    for _ in range(steps):
        s_next = rk4(s, dt, r)
        p1 = rk4(tuple(s[i] + eps*v1[i] for i in range(4)), dt, r)
        p2 = rk4(tuple(s[i] + eps*v2[i] for i in range(4)), dt, r)
        w1 = [(p1[i] - s_next[i]) / eps for i in range(4)]
        w2 = [(p2[i] - s_next[i]) / eps for i in range(4)]
        n1 = math.sqrt(sum(x*x for x in w1))
        if n1 <= 0.0: raise RuntimeError('Zero n1 norm')
        v1 = [x / n1 for x in w1]
        dot = sum(w2[i]*v1[i] for i in range(4))
        u2 = [w2[i] - dot*v1[i] for i in range(4)]
        n2 = math.sqrt(sum(x*x for x in u2))
        if n2 <= 0.0: raise RuntimeError('Zero n2 norm')
        v2 = [x / n2 for x in u2]
        s1 += math.log(n1)
        s2 += math.log(n2)
        s = s_next
        maxr = max(maxr, math.sqrt(sum(x*x for x in s)))
    T = steps * dt
    return s1 / T, s2 / T, maxr

if __name__ == "__main__":
    for r in (0.2, 0.3, 0.4):
        l1, l2, mr = lyap_top2(r)
        print(f"Chen4D r={r}: lambda1={l1:+.5f}, lambda2={l2:+.5f}, maxR={mr:.3f}")
        if not (l1 > 0.1 and l2 > 0.01 and mr < 250.0):
            sys.exit(1)

#!/usr/bin/env python3
import math

def f(s, a):
    x, y, z = s
    b, c, d, e, fv = 0.7, 0.6, 3.5, 0.25, 0.1
    return [(z - b)*x - d*y, d*x + (z - b)*y, c + a*z - (z**3)/3.0 - (x*x + y*y)*(1.0 + e*z) + fv*z*(x**3)]

def rk4(s, dt, a):
    k1 = f(s, a)
    k2 = f([s[i]+0.5*dt*k1[i] for i in range(3)], a)
    k3 = f([s[i]+0.5*dt*k2[i] for i in range(3)], a)
    k4 = f([s[i]+dt*k3[i] for i in range(3)], a)
    return [s[i]+(dt/6.0)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(3)]

if __name__ == "__main__":
    vals = [round(0.85 + 0.01*k, 2) for k in range(21)]
    for a in vals:
        s = [0.1, 0.0, 0.0]
        for _ in range(5000):
            s = rk4(s, 0.01, a)
            assert max(abs(v) for v in s) < 50.0, f"Unbounded at a={a}"
    s = [0.1, 0.0, 0.0]
    for _ in range(2000):
        s = rk4(s, 0.01, 0.95)
    s2 = [s[0]+1e-7, s[1], s[2]]
    acc = 0.0
    for _ in range(10000):
        s = rk4(s, 0.01, 0.95)
        s2 = rk4(s2, 0.01, 0.95)
        d = math.sqrt(sum((s2[i]-s[i])**2 for i in range(3)))
        acc += math.log(d/1e-7)
        s2 = [s[i]+(s2[i]-s[i])*(1e-7/d) for i in range(3)]
    lam = acc / (10000 * 0.01)
    assert lam > 0.05, f"Expected chaotic lambda1 > 0.05, got {lam}"
    print(f"[PASS] Aizawa-Langford: {len(vals)}/{len(vals)} slider values bounded; lambda1(a=0.95) = {lam:.4f} > 0")

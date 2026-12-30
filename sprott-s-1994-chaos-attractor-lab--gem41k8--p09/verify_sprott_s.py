#!/usr/bin/env python3
import math

def f(s, a):
    x, y, z = s
    return [-x - 4.0*y, x + z*z, a + x]

def rk4(s, dt, a):
    k1 = f(s, a)
    k2 = f([s[i]+0.5*dt*k1[i] for i in range(3)], a)
    k3 = f([s[i]+0.5*dt*k2[i] for i in range(3)], a)
    k4 = f([s[i]+dt*k3[i] for i in range(3)], a)
    return [s[i]+(dt/6.0)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(3)]

if __name__ == "__main__":
    vals = [round(0.85 + 0.01*k, 2) for k in range(17)]
    for a in vals:
        s = [0.1, 0.1, 0.1]
        for _ in range(5000):
            s = rk4(s, 0.02, a)
            assert max(abs(v) for v in s) < 100.0, f"Unbounded at a={a}"
    s = [0.1, 0.1, 0.1]
    for _ in range(2000):
        s = rk4(s, 0.02, 1.00)
    s2 = [s[0]+1e-7, s[1], s[2]]
    acc = 0.0
    for _ in range(10000):
        s = rk4(s, 0.02, 1.00)
        s2 = rk4(s2, 0.02, 1.00)
        d = math.sqrt(sum((s2[i]-s[i])**2 for i in range(3)))
        acc += math.log(d/1e-7)
        s2 = [s[i]+(s2[i]-s[i])*(1e-7/d) for i in range(3)]
    lam = acc / (10000 * 0.02)
    assert lam > 0.05, f"Expected chaotic lambda1 > 0.05, got {lam}"
    print(f"[PASS] Sprott S: {len(vals)}/{len(vals)} slider values bounded; lambda1(a=1.00) = {lam:.4f} > 0")

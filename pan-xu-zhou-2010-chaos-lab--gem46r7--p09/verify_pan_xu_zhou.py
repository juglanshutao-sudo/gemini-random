#!/usr/bin/env python3
"""RK4 boundedness & largest Lyapunov exponent verifier for Pan-Xu-Zhou (2010) chaos system."""
import math

def f(s, a, b, c):
    x, y, z = s
    return (a * (y - x), c * x - x * z, x * y - b * z)

def run_test(c_vals=(16.0, 17.0, 18.0, 20.0, 22.0), a=10.0, b=8.0/3.0, dt=0.005, steps=12000):
    bounded = 0
    lams = {}
    for c in c_vals:
        s1, s2 = (1.0, 1.0, 1.0), (1.0 + 1e-7, 1.0, 1.0)
        ok = True; lsum = 0.0; lcnt = 0
        for k in range(steps):
            def rk4(s):
                k1 = f(s, a, b, c)
                k2 = f((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), a, b, c)
                k3 = f((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), a, b, c)
                k4 = f((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), a, b, c)
                return (s[0]+dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
                        s[1]+dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
                        s[2]+dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6)
            s1, s2 = rk4(s1), rk4(s2)
            if not all(math.isfinite(v) and abs(v) < 500 for v in s1):
                ok = False; break
            if k % 10 == 0:
                d = math.dist(s1, s2)
                if d > 0:
                    if k >= 2000:
                        lsum += math.log(d / 1e-7); lcnt += 1
                    sc = 1e-7 / d
                    s2 = (s1[0]+(s2[0]-s1[0])*sc, s1[1]+(s2[1]-s1[1])*sc, s1[2]+(s2[2]-s1[2])*sc)
        if ok:
            bounded += 1
            lams[c] = round(lsum / (lcnt * 10 * dt), 4)
    print(f"Pan-Xu-Zhou (2010): bounded={bounded}/{len(c_vals)}, lambdas={lams}")
    assert bounded == len(c_vals) and lams[18.0] > 0.5
    print("PAN-XU-ZHOU VERIFIED CHAOTIC & BOUNDED.")

if __name__ == "__main__":
    run_test()

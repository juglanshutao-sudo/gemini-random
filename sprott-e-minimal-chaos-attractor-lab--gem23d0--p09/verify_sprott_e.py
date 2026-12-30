#!/usr/bin/env python3
"""RK4 numerical verifier for P09 Sprott Case E attractor."""
import math

def run_sprott_e(a=4.0, dt=0.01, steps=20000):
    def f(s):
        x, y, z = s
        return (y*z, x*x - y, 1.0 - a*x)
    s1 = [1.0, 0.0, 0.0]
    s2 = [1.0001, 0.0, 0.0]
    max_r = 0.0
    max_div = 0.0
    for i in range(steps):
        for idx, s in enumerate((s1, s2)):
            k1 = f(s)
            k2 = f([s[j]+0.5*dt*k1[j] for j in range(3)])
            k3 = f([s[j]+0.5*dt*k2[j] for j in range(3)])
            k4 = f([s[j]+dt*k3[j] for j in range(3)])
            ns = [s[j]+(dt/6.0)*(k1[j]+2*k2[j]+2*k3[j]+k4[j]) for j in range(3)]
            if idx == 0: s1 = ns
            else: s2 = ns
        r1 = math.sqrt(sum(v*v for v in s1))
        r2 = math.sqrt(sum(v*v for v in s2))
        assert math.isfinite(r1) and math.isfinite(r2) and r1 < 100 and r2 < 100, f"Blowup at a={a}"
        if i >= 2000:
            max_r = max(max_r, r1)
            max_div = max(max_div, math.sqrt(sum((s1[j]-s2[j])**2 for j in range(3))))
    return max_r, max_div

if __name__ == "__main__":
    for a in [3.5, 3.8, 4.0, 4.2, 4.5, 5.0]:
        mr, md = run_sprott_e(a=a)
        assert md > 1.0, f"Expected chaotic divergence at a={a}, got {md}"
        if a == 4.0:
            print(f"PASS Sprott E canonical a=4.0: max_radius={mr:.4f}, chaos_max_div={md:.4f}")
    print("PASS Sprott E slider sweep [3.5, 5.0]: 0 blowups")

#!/usr/bin/env python3
"""RK4 numerical verifier for P14 Chen-Lee rigid-body attractor."""
import math

def run_chen_lee(a=5.0, b=-10.0, c=-0.38, dt=0.005, steps=20000):
    def f(s):
        x, y, z = s
        return (a*x - y*z, b*y + x*z, c*z + (x*y)/3.0)
    s1 = [1.0, 0.0, 4.5]
    s2 = [1.0001, 0.0, 4.5]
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
        assert math.isfinite(r1) and math.isfinite(r2) and r1 < 1000 and r2 < 1000, f"Blowup at a={a},c={c}"
        if i >= 2000:
            max_r = max(max_r, r1)
            max_div = max(max_div, math.sqrt(sum((s1[j]-s2[j])**2 for j in range(3))))
    return max_r, max_div

if __name__ == "__main__":
    for a in [4.0, 4.5, 5.0, 5.5, 6.0]:
        for c in [-0.45, -0.38, -0.32]:
            mr, md = run_chen_lee(a=a, b=-10.0, c=c)
            if a == 5.0 and c == -0.38:
                assert md > 10.0
                print(f"PASS Chen-Lee canonical (5,-10,-0.38): max_radius={mr:.4f}, chaos_max_div={md:.4f}")
    print("PASS Chen-Lee slider sweep a∈[4,6], c∈[-0.45,-0.32]: 0 blowups")

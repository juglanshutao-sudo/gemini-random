#!/usr/bin/env python3
import math

def rk4_sprott(A, y0=(-0.5, 0.0, 0.0), dt=0.01, steps=20000, trans=4000):
    def f(s):
        x, v, a = s
        return (v, a, -A*a + v*v - x)
    def step(s, h):
        k1 = f(s)
        k2 = f((s[0]+0.5*h*k1[0], s[1]+0.5*h*k1[1], s[2]+0.5*h*k1[2]))
        k3 = f((s[0]+0.5*h*k2[0], s[1]+0.5*h*k2[1], s[2]+0.5*h*k2[2]))
        k4 = f((s[0]+h*k3[0], s[1]+h*k3[1], s[2]+h*k3[2]))
        return (s[0]+h*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
                s[1]+h*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
                s[2]+h*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6)
    s = y0
    for _ in range(trans):
        s = step(s, dt)
    eps = 1e-7
    sp = (s[0]+eps, s[1], s[2])
    lyap_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = step(s, dt)
        sp = step(sp, dt)
        dx, dv, da = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        d = math.sqrt(dx*dx + dv*dv + da*da)
        lyap_sum += math.log(d/eps)
        sp = (s[0]+dx*eps/d, s[1]+dv*eps/d, s[2]+da*eps/d)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if r > max_r: max_r = r
    return lyap_sum / (steps * dt), max_r

for A in [2.017, 2.025, 2.040]:
    l1, mr = rk4_sprott(A)
    assert math.isfinite(l1) and mr < 25.0, f"Unbounded at A={A}"
    print(f"A={A}: lambda1={l1:+.5f}, maxR={mr:.4f}")
l1_classic, _ = rk4_sprott(2.017)
assert l1_classic > 0.02, f"Expected chaotic lambda1 > 0.02 at A=2.017, got {l1_classic}"
print("P09 SPROTT JERK VERIFY PASS")

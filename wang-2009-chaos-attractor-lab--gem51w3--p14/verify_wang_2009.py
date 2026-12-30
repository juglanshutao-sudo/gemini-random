#!/usr/bin/env python3
"""RK4 & Benettin Maximal Lyapunov Exponent verifier for Wang-Sun (2009) 3D chaotic system."""
import math

def f(s, a=4.0, b=0.6):
    x, y, z = s
    return (x - y * z, -a * y + x * z, -b * z + x * y)

def rk4(s, dt, a, b):
    k1 = f(s, a, b)
    k2 = f((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), a, b)
    k3 = f((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), a, b)
    k4 = f((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), a, b)
    return tuple(s[i] + (dt/6.0)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(3))

def benettin_lyap(b_val, a=4.0, dt=0.005, warm=4000, steps=18000, renorm=10):
    s = (0.5, 0.5, 0.5)
    for _ in range(warm):
        s = rk4(s, dt, a, b_val)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0; maxr = 0.0; n_re = 0
    for step in range(1, steps + 1):
        s = rk4(s, dt, a, b_val)
        sp = rk4(sp, dt, a, b_val)
        r = math.sqrt(s[0]*s[0] + s[1]*s[1] + s[2]*s[2])
        if r > maxr: maxr = r
        if step % renorm == 0:
            dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
            d = math.sqrt(dx*dx + dy*dy + dz*dz)
            acc += math.log(d / eps)
            scale = eps / d
            sp = (s[0]+dx*scale, s[1]+dy*scale, s[2]+dz*scale)
            n_re += 1
    return acc / (n_re * renorm * dt), maxr

if __name__ == "__main__":
    for b_val in (0.55, 0.60, 0.65):
        lam, maxr = benettin_lyap(b_val)
        div = 1.0 - 4.0 - b_val
        assert lam > 0.05 and maxr < 50.0
        print(f"PASS Wang-2009 b={b_val}: lambda1={lam:.4f}, maxR={maxr:.2f}, div={div:.2f}")

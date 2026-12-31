#!/usr/bin/env python3
"""RK4 + Benettin maximal Lyapunov verifier for Li-Sprott (2014) symmetric double-wing chaotic flow:
dx = y - x, dy = -x*z, dz = x*y - a."""
import math

def deriv(s, a):
    x, y, z = s
    return (y - x, -x * z, x * y - a)

def rk4_step(s, dt, a):
    k1 = deriv(s, a)
    s2 = tuple(s[i] + 0.5 * dt * k1[i] for i in range(3))
    k2 = deriv(s2, a)
    s3 = tuple(s[i] + 0.5 * dt * k2[i] for i in range(3))
    k3 = deriv(s3, a)
    s4 = tuple(s[i] + dt * k3[i] for i in range(3))
    k4 = deriv(s4, a)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2*k2[i] + 2*k3[i] + k4[i]) for i in range(3))

def benettin_mle(a, dt=0.01, warmup=4000, steps=18000, renorm=10):
    s = (0.5, 0.5, 0.5)
    for _ in range(warmup):
        s = rk4_step(s, dt, a)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    lsum = 0.0; cnt = 0; max_r = 0.0
    for k in range(1, steps + 1):
        s = rk4_step(s, dt, a)
        sp = rk4_step(sp, dt, a)
        max_r = max(max_r, math.sqrt(s[0]**2 + s[1]**2 + s[2]**2))
        if k % renorm == 0:
            dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
            d = math.sqrt(dx*dx + dy*dy + dz*dz)
            if d > 0.0:
                lsum += math.log(d / eps)
                cnt += 1
                sp = (s[0] + eps * dx / d, s[1] + eps * dy / d, s[2] + eps * dz / d)
    return lsum / (cnt * renorm * dt), max_r

if __name__ == "__main__":
    for a in (1.0, 1.3, 1.6):
        lam, mr = benettin_mle(a)
        print(f"a={a:.2f}: lambda1={lam:+.5f}, maxR={mr:.3f}")
        assert lam > 0.01 and mr < 100.0
    print("LI-SPROTT VERIFY PASS")

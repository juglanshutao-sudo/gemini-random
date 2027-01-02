#!/usr/bin/env python3
"""RK4 & Benettin Maximal Lyapunov Exponent Verifier for Hadley (1982) Atmospheric Circulation Chaos."""
import math

def deriv(x, y, z, a=0.25, b=4.0, F=8.0, G=1.0):
    return (-y * y - z * z - a * x + a * F, x * y - b * x * z - y + G, b * x * y + x * z - z)

def rk4_step(s, dt, a, b, F, G):
    k1 = deriv(*s, a, b, F, G)
    k2 = deriv(*(s[i] + 0.5 * dt * k1[i] for i in range(3)), a, b, F, G)
    k3 = deriv(*(s[i] + 0.5 * dt * k2[i] for i in range(3)), a, b, F, G)
    k4 = deriv(*(s[i] + dt * k3[i] for i in range(3)), a, b, F, G)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3))

def benettin_mle(a=0.25, b=4.0, F=8.0, G=1.0, dt=0.01, transient=2000, steps=15000, renorm=10):
    s = (0.1, 0.0, 0.0)
    for _ in range(transient):
        s = rk4_step(s, dt, a, b, F, G)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    max_r = 0.0
    lyap_sum = 0.0
    n_renorm = 0
    for step in range(1, steps + 1):
        s = rk4_step(s, dt, a, b, F, G)
        sp = rk4_step(sp, dt, a, b, F, G)
        max_r = max(max_r, math.sqrt(sum(v * v for v in s)))
        if step % renorm == 0:
            diff = tuple(sp[i] - s[i] for i in range(3))
            d = math.sqrt(sum(v * v for v in diff))
            lyap_sum += math.log(d / eps)
            sp = tuple(s[i] + eps * diff[i] / d for i in range(3))
            n_renorm += 1
    mle = lyap_sum / (n_renorm * renorm * dt)
    return mle, max_r

if __name__ == "__main__":
    for F_val in (7.5, 8.0, 8.5):
        mle, mr = benettin_mle(F=F_val)
        assert mle > 0.05 and mr < 20.0, f"Unexpected MLE={mle}, maxR={mr}"
        print(f"HADLEY F={F_val}: lambda1={mle:+.5f}, maxR={mr:.3f}")

#!/usr/bin/env python3
"""RK4 & Benettin Maximal Lyapunov Exponent Verifier for Chen-Ueta (1999) Chaotic System."""
import math

def deriv(x, y, z, a=35.0, b=3.0, c=28.0):
    return (a * (y - x), (c - a) * x - x * z + c * y, x * y - b * z)

def rk4_step(s, dt, a, b, c):
    k1 = deriv(*s, a, b, c)
    k2 = deriv(*(s[i] + 0.5 * dt * k1[i] for i in range(3)), a, b, c)
    k3 = deriv(*(s[i] + 0.5 * dt * k2[i] for i in range(3)), a, b, c)
    k4 = deriv(*(s[i] + dt * k3[i] for i in range(3)), a, b, c)
    return tuple(s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3))

def benettin_mle(a=35.0, b=3.0, c=28.0, dt=0.002, transient=2000, steps=12000, renorm=10):
    s = (-10.0, 0.0, 37.0)
    for _ in range(transient):
        s = rk4_step(s, dt, a, b, c)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    max_r = 0.0
    lyap_sum = 0.0
    n_renorm = 0
    for step in range(1, steps + 1):
        s = rk4_step(s, dt, a, b, c)
        sp = rk4_step(sp, dt, a, b, c)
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
    for c_val in (26.0, 27.0, 28.0):
        mle, mr = benettin_mle(c=c_val)
        assert mle > 0.5 and mr < 100.0, f"Unexpected MLE={mle}, maxR={mr}"
        print(f"CHEN-UETA c={c_val}: lambda1={mle:+.5f}, maxR={mr:.3f}")

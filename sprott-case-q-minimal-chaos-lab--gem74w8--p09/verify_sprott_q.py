#!/usr/bin/env python3
"""P09 Verifier: Sprott Case Q (1994) Chaotic Flow — Benettin Max Lyapunov Exponent"""
import math

def deriv(s, a=3.1):
    x, y, z = s
    return (-z, x - y, a * x + y * y + 0.5 * z)

def rk4(s, dt, a):
    k1 = deriv(s, a)
    k2 = deriv((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), a)
    k3 = deriv((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), a)
    k4 = deriv((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), a)
    return (s[0]+dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
            s[1]+dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
            s[2]+dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6)

def benettin_lyap(a=3.1, dt=0.01, warmup=4000, steps=20000, renorm=10):
    s = (0.1, 0.1, 0.1)
    for _ in range(warmup):
        s = rk4(s, dt, a)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0; cnt = 0; max_r = 0.0
    for i in range(1, steps + 1):
        s = rk4(s, dt, a); sp = rk4(sp, dt, a)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if r > max_r: max_r = r
        if i % renorm == 0:
            dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
            dist = math.sqrt(dx*dx + dy*dy + dz*dz)
            acc += math.log(dist / eps); cnt += 1
            sp = (s[0] + eps*dx/dist, s[1] + eps*dy/dist, s[2] + eps*dz/dist)
    return acc / (cnt * renorm * dt), max_r

if __name__ == "__main__":
    for a in (3.08, 3.10, 3.15):
        lam, mr = benettin_lyap(a)
        assert lam > 0.01 and mr < 50.0, f"Unexpected non-chaotic or divergent a={a}: lam={lam}, mr={mr}"
        print(f"Sprott-Q a={a:.2f}: lambda1={lam:+.5f}, maxR={mr:.3f}")

#!/usr/bin/env python3
"""RK4 + Benettin maximal Lyapunov verifier for Sprott Case G (1994):
  dx = a*x + z, dy = x*z - y, dz = -x + y (classic chaos at a=0.40).
"""
import math

def deriv(s, a):
    x, y, z = s
    return (a * x + z, x * z - y, -x + y)

def rk4_step(s, dt, a):
    k1 = deriv(s, a)
    k2 = deriv((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), a)
    k3 = deriv((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), a)
    k4 = deriv((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), a)
    return (s[0]+dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6,
            s[1]+dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6,
            s[2]+dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6)

def lyapunov(a, dt=0.01, warm=6000, steps=45000):
    s = (0.1, 0.1, 0.1)
    for _ in range(warm):
        s = rk4_step(s, dt, a)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4_step(s, dt, a)
        sp = rk4_step(sp, dt, a)
        max_r = max(max_r, math.sqrt(s[0]**2 + s[1]**2 + s[2]**2))
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        acc += math.log(d / eps)
        sp = (s[0] + eps*dx/d, s[1] + eps*dy/d, s[2] + eps*dz/d)
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    for a in (0.40, 0.41, 0.42):
        lam, mr = lyapunov(a)
        assert lam > 0.01 and mr < 20.0, f"Failed chaos check at a={a}: lam={lam}, mr={mr}"
        print(f"Sprott-G a={a:.2f}: lambda1={lam:+.5f}, maxR={mr:.3f}")

#!/usr/bin/env python3
"""Benettin maximal Lyapunov exponent verifier for Elwakil-Kennedy (2001) chaotic oscillator."""
import math

def deriv(s, a=0.8):
    x, y, z = s
    # Smooth high-gain signum approximation tanh(80*x) for C^1 Benettin tangent evolution
    return (y, z, -a * (x + y + z - math.tanh(80.0 * x)))

def rk4(s, dt, a):
    k1 = deriv(s, a)
    k2 = deriv((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), a)
    k3 = deriv((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), a)
    k4 = deriv((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), a)
    return (s[0]+dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6.0,
            s[1]+dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6.0,
            s[2]+dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6.0)

def benettin_lyap(a=0.8, dt=0.01, warmup=4000, steps=25000):
    s = (0.1, 0.2, -0.1)
    for _ in range(warmup):
        s = rk4(s, dt, a)
    eps = 1e-7
    sp = (s[0] + eps, s[1], s[2])
    lsum, max_r = 0.0, 0.0
    for _ in range(steps):
        s = rk4(s, dt, a)
        sp = rk4(sp, dt, a)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if r > max_r: max_r = r
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        lsum += math.log(d / eps)
        sp = (s[0] + dx/d*eps, s[1] + dy/d*eps, s[2] + dz/d*eps)
    return lsum / (steps * dt), max_r

if __name__ == "__main__":
    for a in (0.72, 0.80, 0.85):
        lam, mr = benettin_lyap(a=a)
        assert lam > 0.02 and mr < 10.0, f"Elwakil failed at a={a}: lam={lam}, mr={mr}"
        print(f"ELWAKIL a={a}: lambda1={lam:+.5f}, maxR={mr:.3f}")

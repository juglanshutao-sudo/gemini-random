#!/usr/bin/env python3
"""Benettin maximal Lyapunov exponent verifier for P09 Malkus Waterwheel (1972)."""
import math

def deriv(s, q1, nu=10.0, K=1.0):
    w, a1, b1 = s
    return (-nu * w + b1, q1 - K * a1 - w * b1, w * a1 - K * b1)

def rk4_step(s, dt, q1):
    k1 = deriv(s, q1)
    k2 = deriv([s[i]+0.5*dt*k1[i] for i in range(3)], q1)
    k3 = deriv([s[i]+0.5*dt*k2[i] for i in range(3)], q1)
    k4 = deriv([s[i]+dt*k3[i] for i in range(3)], q1)
    return [s[i]+(dt/6.0)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(3)]

def main():
    dt = 0.005
    for q1 in (240.0, 280.0, 320.0):
        s = [1.0, 1.0, 1.0]
        for _ in range(4000): s = rk4_step(s, dt, q1)
        eps = 1e-7; sp = [s[0]+eps, s[1], s[2]]
        lsum, maxr = 0.0, 0.0
        for _ in range(20000):
            s = rk4_step(s, dt, q1); sp = rk4_step(sp, dt, q1)
            d = math.sqrt(sum((sp[i]-s[i])**2 for i in range(3)))
            lsum += math.log(d / eps)
            sp = [s[i] + (sp[i]-s[i])*(eps/d) for i in range(3)]
            maxr = max(maxr, math.sqrt(sum(v*v for v in s)))
        lam1 = lsum / (20000 * dt)
        assert lam1 > 0.1 and maxr < 500.0
        print(f"Malkus q1={q1}: lambda1={lam1:+.5f}, maxR={maxr:.3f}")

if __name__ == "__main__":
    main()

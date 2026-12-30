#!/usr/bin/env python3
import math

def rk4_lyap(alpha, beta=14.87, dt=0.005, steps=12000, burn=2000):
    def f(s):
        x, y, z = s
        return (alpha * (y - (x**3 / 16.0 - x / 6.0)), x - y + z, -beta * y)
    def step(s):
        k1 = f(s)
        k2 = f([s[i]+0.5*dt*k1[i] for i in range(3)])
        k3 = f([s[i]+0.5*dt*k2[i] for i in range(3)])
        k4 = f([s[i]+dt*k3[i] for i in range(3)])
        return [s[i]+(dt/6.0)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(3)]
    y = [0.1, 0.0, 0.0]
    for _ in range(burn): y = step(y)
    eps = 1e-7
    yp = [y[0]+eps, y[1], y[2]]
    lsum = 0.0; maxR = 0.0
    for _ in range(steps):
        y = step(y); yp = step(yp)
        d = math.sqrt(sum((yp[i]-y[i])**2 for i in range(3)))
        lsum += math.log(d / eps)
        yp = [y[i] + eps*(yp[i]-y[i])/d for i in range(3)]
        maxR = max(maxR, math.sqrt(y[0]**2+y[1]**2+y[2]**2))
    return lsum / (steps * dt), maxR

if __name__ == "__main__":
    for a in (9.5, 10.0, 10.5):
        lam, mr = rk4_lyap(a)
        print(f"Smooth-Cubic-Chua alpha={a}: lam1={lam:.4f}, maxR={mr:.2f}")
        assert lam > 0.25 and mr < 10.0
    print("PASS: Smooth Cubic Chua attractor verified.")

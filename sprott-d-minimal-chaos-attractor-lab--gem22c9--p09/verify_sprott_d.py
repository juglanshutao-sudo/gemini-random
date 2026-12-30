#!/usr/bin/env python3
# RK4 numerical verification for Sprott Case D chaotic attractor.
import math

def deriv(s, c=3.0):
    x, y, z = s
    return (-y, x + z, x * z + c * y * y)

def rk4(s, dt, c=3.0):
    k1 = deriv(s, c)
    k2 = deriv((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), c)
    k3 = deriv((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), c)
    k4 = deriv((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), c)
    return (
        s[0] + (dt/6.0)*(k1[0]+2*k2[0]+2*k3[0]+k4[0]),
        s[1] + (dt/6.0)*(k1[1]+2*k2[1]+2*k3[1]+k4[1]),
        s[2] + (dt/6.0)*(k1[2]+2*k2[2]+2*k3[2]+k4[2]),
    )

def main():
    s1 = (-0.1, 0.0, 0.0)
    s2 = (-0.1 + 1e-5, 0.0, 0.0)
    dt = 0.015
    for _ in range(1500):
        s1 = rk4(s1, dt, 3.0)
        s2 = rk4(s2, dt, 3.0)
    max_r = 0.0
    max_div = 0.0
    for _ in range(7000):
        s1 = rk4(s1, dt, 3.0)
        s2 = rk4(s2, dt, 3.0)
        r = math.sqrt(s1[0]**2 + s1[1]**2 + s1[2]**2)
        assert math.isfinite(r) and r < 20.0, f"Diverged: {r}"
        max_r = max(max_r, r)
        div = math.sqrt((s1[0]-s2[0])**2 + (s1[1]-s2[1])**2 + (s1[2]-s2[2])**2)
        max_div = max(max_div, div)
    assert max_div > 1.0, f"Insufficient chaotic divergence: {max_div}"
    print(f"Sprott-D RK4 PASS: max_radius={max_r:.4f}, chaos_max_div={max_div:.4f}")

if __name__ == "__main__":
    main()

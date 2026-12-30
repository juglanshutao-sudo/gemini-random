#!/usr/bin/env python3
"""25-point 2D parameter grid boundedness & Benettin Lyapunov verifier for Pehlivan-Wei (2010) attractor."""
import math
import sys

def deriv(x, y, z, a, b):
    return (y - y * z, y + y * z - a * x, b - x * y - y * y)

def rk4_step(s, dt, a, b):
    x, y, z = s
    k1 = deriv(x, y, z, a, b)
    k2 = deriv(x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1], z + 0.5 * dt * k1[2], a, b)
    k3 = deriv(x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1], z + 0.5 * dt * k2[2], a, b)
    k4 = deriv(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2], a, b)
    return (
        x + (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
        y + (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
        z + (dt / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]),
    )

def verify_point(a, b, dt=0.01, trans=2000, steps=8000):
    eps = 1e-7
    s = (0.5, 0.5, 0.5)
    sp = (s[0] + eps, s[1], s[2])
    lsum = 0.0
    max_r = 0.0
    for i in range(trans + steps):
        s = rk4_step(s, dt, a, b)
        sp = rk4_step(sp, dt, a, b)
        r = math.sqrt(s[0] * s[0] + s[1] * s[1] + s[2] * s[2])
        if not math.isfinite(r) or r > 100.0:
            return False, None, float("inf")
        if r > max_r:
            max_r = r
        dx, dy, dz = sp[0] - s[0], sp[1] - s[1], sp[2] - s[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if dist > 0.0:
            if i >= trans:
                lsum += math.log(dist / eps)
            sc = eps / dist
            sp = (s[0] + dx * sc, s[1] + dy * sc, s[2] + dz * sc)
    return True, lsum / (steps * dt), max_r

def main():
    a_vals = [1.8, 1.9, 2.0, 2.1, 2.2]
    b_vals = [1.8, 1.9, 2.0, 2.1, 2.2]
    bounded = 0
    default_lam = None
    for a in a_vals:
        for b in b_vals:
            ok, lam, mr = verify_point(a, b)
            if ok:
                bounded += 1
            if a == 2.0 and b == 2.0:
                default_lam = lam
                print(f"Default (a=2.0, b=2.0): lambda1={lam:.4f}, max_r={mr:.2f}")
    print(f"Pehlivan-Wei 25-point 2D slider grid bounded: {bounded}/25")
    sys.exit(0 if (bounded == 25 and default_lam is not None and default_lam > 0.0) else 1)

if __name__ == "__main__":
    main()

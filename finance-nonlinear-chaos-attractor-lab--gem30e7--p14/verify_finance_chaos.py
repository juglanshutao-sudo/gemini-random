#!/usr/bin/env python3
"""25-point 2D parameter grid boundedness and Benettin Lyapunov verifier for 3D Financial Chaos System."""
import math
import sys

def deriv(x, y, z, a, c):
    b = 0.2
    return (
        z + (y - a) * x,
        1.0 - b * y - x * x,
        -x - c * z,
    )

def rk4_step(s, dt, a, c):
    x, y, z = s
    k1 = deriv(x, y, z, a, c)
    k2 = deriv(x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1], z + 0.5 * dt * k1[2], a, c)
    k3 = deriv(x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1], z + 0.5 * dt * k2[2], a, c)
    k4 = deriv(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2], a, c)
    return (
        x + (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
        y + (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
        z + (dt / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]),
    )

def verify_point(a, c, dt=0.01, trans=2000, steps=8000):
    eps = 1e-7
    s = (0.5, 1.0, 0.2)
    sp = (s[0] + eps, s[1], s[2])
    lsum = 0.0
    max_r = 0.0
    for i in range(trans + steps):
        s = rk4_step(s, dt, a, c)
        sp = rk4_step(sp, dt, a, c)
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
            scale = eps / dist
            sp = (s[0] + dx * scale, s[1] + dy * scale, s[2] + dz * scale)
    return True, lsum / (steps * dt), max_r

def main():
    a_vals = [0.7, 0.8, 0.9, 1.0, 1.1]
    c_vals = [1.0, 1.1, 1.2, 1.3, 1.4]
    bounded = 0
    total = len(a_vals) * len(c_vals)
    default_lam = None
    for a in a_vals:
        for c in c_vals:
            ok, lam, mr = verify_point(a, c)
            if ok:
                bounded += 1
            if a == 0.9 and c == 1.2:
                default_lam = lam
                print(f"Default (a=0.9, c=1.2): lambda1={lam:.4f}, max_r={mr:.2f}")
    print(f"Finance Chaos 25-point 2D slider grid bounded: {bounded}/{total}")
    sys.exit(0 if (bounded == total and default_lam is not None and default_lam > 0.0) else 1)

if __name__ == "__main__":
    main()

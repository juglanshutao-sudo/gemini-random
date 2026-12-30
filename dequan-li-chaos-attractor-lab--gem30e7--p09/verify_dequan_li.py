#!/usr/bin/env python3
"""25-point 2D parameter grid boundedness and Benettin Lyapunov verifier for Dequan Li attractor."""
import math
import sys

def deriv(x, y, z, a, f):
    c, d, e, k = 1.833, 0.16, 0.65, 55.0
    return (
        a * (y - x) + d * x * z,
        k * x + f * y - x * z,
        c * z + x * y - e * x * x,
    )

def rk4_step(s, dt, a, f):
    x, y, z = s
    k1 = deriv(x, y, z, a, f)
    k2 = deriv(x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1], z + 0.5 * dt * k1[2], a, f)
    k3 = deriv(x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1], z + 0.5 * dt * k2[2], a, f)
    k4 = deriv(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2], a, f)
    return (
        x + (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
        y + (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
        z + (dt / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]),
    )

def verify_point(a, f, dt=0.001, trans=2000, steps=6000):
    eps = 1e-7
    s = (0.349, 0.0, -0.16)
    sp = (s[0] + eps, s[1], s[2])
    lsum = 0.0
    max_r = 0.0
    for i in range(trans + steps):
        s = rk4_step(s, dt, a, f)
        sp = rk4_step(sp, dt, a, f)
        r = math.sqrt(s[0] * s[0] + s[1] * s[1] + s[2] * s[2])
        if not math.isfinite(r) or r > 1000.0:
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
    a_vals = [37.0, 38.5, 40.0, 41.5, 43.0]
    f_vals = [18.0, 19.0, 20.0, 21.0, 22.0]
    bounded = 0
    total = len(a_vals) * len(f_vals)
    default_lam = None
    for a in a_vals:
        for f in f_vals:
            ok, lam, mr = verify_point(a, f)
            if ok:
                bounded += 1
            if a == 40.0 and f == 20.0:
                default_lam = lam
                print(f"Default (a=40.0, f=20.0): lambda1={lam:.4f}, max_r={mr:.2f}")
    print(f"Dequan Li 25-point 2D slider grid bounded: {bounded}/{total}")
    sys.exit(0 if (bounded == total and default_lam is not None and default_lam > 0.0) else 1)

if __name__ == "__main__":
    main()

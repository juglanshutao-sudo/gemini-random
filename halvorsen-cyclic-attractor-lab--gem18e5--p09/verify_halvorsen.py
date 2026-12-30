#!/usr/bin/env python3
'Numerical verification for P09: Halvorsen Cyclically Symmetric Chaotic Attractor (RK4).'
import json, math

def rk4(x, y, z, dt, a=1.4):
    def f(u, v, w):
        return -a*u - 4*v - 4*w - v*v, -a*v - 4*w - 4*u - w*w, -a*w - 4*u - 4*v - u*u
    k1 = f(x, y, z)
    k2 = f(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2])
    k3 = f(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2])
    k4 = f(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2])
    return (
        x + (dt/6)*(k1[0]+2*k2[0]+2*k3[0]+k4[0]),
        y + (dt/6)*(k1[1]+2*k2[1]+2*k3[1]+k4[1]),
        z + (dt/6)*(k1[2]+2*k2[2]+2*k3[2]+k4[2]),
    )

def main():
    dt = 0.005
    # 1. Boundedness & chaos sensitivity at a=1.4
    x1, y1, z1 = -1.48, -1.51, 2.04
    x2, y2, z2 = -1.48 + 1e-6, -1.51, 2.04
    max_r = 0.0
    max_div = 0.0
    for _ in range(12000):
        x1, y1, z1 = rk4(x1, y1, z1, dt, 1.4)
        x2, y2, z2 = rk4(x2, y2, z2, dt, 1.4)
        r = math.sqrt(x1*x1 + y1*y1 + z1*z1)
        assert math.isfinite(r) and r < 40.0, f"Boundedness failed: {r}"
        max_r = max(max_r, r)
        max_div = max(max_div, math.sqrt((x1-x2)**2 + (y1-y2)**2 + (z1-z2)**2))
    assert max_div > 5.0, f"Expected chaotic divergence at a=1.4, got {max_div}"
    # 2. C3 cyclic permutation invariance check
    a1, b1, c1 = rk4(-1.48, -1.51, 2.04, dt, 1.4)
    a2, b2, c2 = rk4(-1.51, 2.04, -1.48, dt, 1.4)
    assert abs(b1 - a2) < 1e-12 and abs(c1 - b2) < 1e-12 and abs(a1 - c2) < 1e-12, "C3 symmetry broken"
    # 3. Verify slider range [1.24, 2.10] remains bounded
    for a_val in (1.24, 1.40, 1.80, 2.10):
        tx, ty, tz = -1.48, -1.51, 2.04
        for _ in range(10500):
            tx, ty, tz = rk4(tx, ty, tz, dt, a_val)
            assert math.isfinite(tx) and (tx*tx + ty*ty + tz*tz) < 10000.0, f"Slider a={a_val} diverged"
    print(json.dumps({"status": "PASS", "max_radius": round(max_r, 3), "chaos_max_div": round(max_div, 3), "c3_symmetric": True, "slider_range_bounded": True}, indent=2))

if __name__ == "__main__":
    main()

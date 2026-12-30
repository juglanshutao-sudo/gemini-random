#!/usr/bin/env python3
'Numerical verification for P14: Thomas Cyclically Symmetric Attractor (RK4).'
import json, math

def rk4(x, y, z, dt, b=0.18):
    def f(u, v, w):
        return math.sin(v) - b*u, math.sin(w) - b*v, math.sin(u) - b*w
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
    dt = 0.05
    # 1. Chaos sensitivity at b=0.18
    x1, y1, z1 = 0.1, 0.0, -0.1
    x2, y2, z2 = 0.1 + 1e-6, 0.0, -0.1
    max_div = 0.0
    for _ in range(25000):
        x1, y1, z1 = rk4(x1, y1, z1, dt, 0.18)
        x2, y2, z2 = rk4(x2, y2, z2, dt, 0.18)
        assert math.isfinite(x1) and abs(x1) < 20.0
        max_div = max(max_div, math.sqrt((x1-x2)**2 + (y1-y2)**2 + (z1-z2)**2))
    assert max_div > 1.5, f"Expected chaos at b=0.18, got {max_div}"

    # 2. Fixed-point convergence at b=0.50 (above Hopf threshold b=0.32899)
    fx, fy, fz = 1.2, -0.8, 0.5
    for _ in range(6000):
        fx, fy, fz = rk4(fx, fy, fz, dt, 0.50)
    nx, ny, nz = rk4(fx, fy, fz, dt, 0.50)
    fp_step = math.sqrt((nx-fx)**2 + (ny-fy)**2 + (nz-fz)**2)
    assert fp_step < 1e-6, f"Expected fixed point at b=0.50, got step={fp_step}"
    # 3. Hopf limit-cycle oscillation at b=0.25 + C3 cyclic symmetry
    lx, ly, lz = 0.1, 0.0, -0.1
    for _ in range(4000): lx, ly, lz = rk4(lx, ly, lz, dt, 0.25)
    xs = []
    for _ in range(2000):
        lx, ly, lz = rk4(lx, ly, lz, dt, 0.25); xs.append(lx)
    lc_amp = max(xs) - min(xs)
    assert lc_amp > 1.0, f"Expected limit-cycle oscillation at b=0.25, got {lc_amp}"
    a1, b1, c1 = rk4(0.1, 0.2, -0.3, dt, 0.18)
    a2, b2, c2 = rk4(0.2, -0.3, 0.1, dt, 0.18)
    assert abs(b1 - a2) < 1e-12 and abs(c1 - b2) < 1e-12 and abs(a1 - c2) < 1e-12
    print(json.dumps({"status": "PASS", "chaos_max_div_b018": round(max_div, 3), "limit_cycle_amp_b025": round(lc_amp, 3), "fixed_point_step_b050": fp_step, "c3_symmetric": True}, indent=2))

if __name__ == "__main__":
    main()

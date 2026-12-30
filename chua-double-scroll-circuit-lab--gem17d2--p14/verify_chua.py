#!/usr/bin/env python3
'Numerical verification for P14: Chua Double-Scroll Circuit RK4 + divergence detection.'
import json, math

M0, M1 = -8.0 / 7.0, -5.0 / 7.0

def chua_h(x):
    return M1 * x + 0.5 * (M0 - M1) * (abs(x + 1.0) - abs(x - 1.0))

def rk4_step(x, y, z, dt, alpha=15.6, beta=28.0):
    def f(xx, yy, zz):
        return alpha * (yy - xx - chua_h(xx)), xx - yy + zz, -beta * yy
    k1 = f(x, y, z)
    k2 = f(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2])
    k3 = f(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2])
    k4 = f(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2])
    return (
        x + (dt/6)*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0]),
        y + (dt/6)*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1]),
        z + (dt/6)*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2]),
    )

def main():
    x, y, z = 0.7, 0.0, 0.0
    dt = 0.005
    left = right = 0
    for _ in range(30000):
        x, y, z = rk4_step(x, y, z, dt)
        assert abs(x) < 10.0 and math.isfinite(x), "Trajectory diverged"
        if x < 0:
            left += 1
        else:
            right += 1
    assert left > 2000 and right > 2000, f"Expected double-scroll visits, got left={left}, right={right}"
    # Sensitivity check
    x1, y1, z1 = 0.7, 0.0, 0.0
    x2, y2, z2 = 0.7 + 1e-6, 0.0, 0.0
    max_d = 0.0
    for _ in range(20000):
        x1, y1, z1 = rk4_step(x1, y1, z1, dt)
        x2, y2, z2 = rk4_step(x2, y2, z2, dt)
        max_d = max(max_d, math.sqrt((x1-x2)**2 + (y1-y2)**2 + (z1-z2)**2))
    assert max_d > 2.0, f"Chaos divergence too small: {max_d}"
    # Unstable corner check (alpha=16.5, beta=14.0): must detect divergence cleanly
    ux, uy, uz = 0.7, 0.0, 0.0
    diverged = False
    for _ in range(4000):
        ux, uy, uz = rk4_step(ux, uy, uz, dt, alpha=16.5, beta=14.0)
        if not math.isfinite(ux) or abs(ux) > 100.0:
            diverged = True
            break
    assert diverged, "Expected unstable corner (alpha=16.5, beta=14.0) to trigger divergence guard"
    print(json.dumps({"status": "PASS", "dt": dt, "left_lobe": left, "right_lobe": right, "chaos_max_div": round(max_d, 3), "unstable_corner_guarded": diverged}, indent=2))

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
'Numerical verification for P09: Rossler Attractor RK4 period-doubling (P1/P2/P4) vs chaos divergence.'
import json, math

def rk4_step(x, y, z, dt, a=0.2, b=0.2, c=5.7):
    def f(xx, yy, zz):
        return -yy - zz, xx + a * yy, b + zz * (xx - c)
    k1 = f(x, y, z)
    k2 = f(x + 0.5*dt*k1[0], y + 0.5*dt*k1[1], z + 0.5*dt*k1[2])
    k3 = f(x + 0.5*dt*k2[0], y + 0.5*dt*k2[1], z + 0.5*dt*k2[2])
    k4 = f(x + dt*k3[0], y + dt*k3[1], z + dt*k3[2])
    return (
        x + (dt/6)*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0]),
        y + (dt/6)*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1]),
        z + (dt/6)*(k1[2] + 2*k2[2] + 2*k3[2] + k4[2]),
    )

def poincare_clusters(c_val, dt=0.02, transient=20000, sample=15000, tol=0.03):
    x, y, z = 1.0, 1.0, 0.1
    for _ in range(transient):
        x, y, z = rk4_step(x, y, z, dt, c=c_val)
    ys = []
    for _ in range(sample):
        nx, ny, nz = rk4_step(x, y, z, dt, c=c_val)
        if x < 0.0 <= nx:
            alpha = -x / (nx - x)
            ys.append(y + alpha * (ny - y))
        x, y, z = nx, ny, nz
    ys.sort()
    clusters = []
    for v in ys:
        if not clusters or v - clusters[-1][-1] > tol:
            clusters.append([v])
        else:
            clusters[-1].append(v)
    return len(clusters), (max(ys) - min(ys)) if ys else 0.0, len(ys)

def main():
    dt = 0.02
    k1, spread_p1, n1 = poincare_clusters(2.5, dt=dt)
    assert k1 == 1 and spread_p1 < 0.005, f"Period-1 failed: clusters={k1}, spread={spread_p1}"
    k2, _, _ = poincare_clusters(3.5, dt=dt)
    assert k2 == 2, f"Period-2 failed: clusters={k2}"
    k4, _, _ = poincare_clusters(4.1, dt=dt, transient=35000, sample=25000, tol=0.02)
    assert k4 == 4, f"Period-4 failed: clusters={k4}"

    # Chaos sensitivity at c=5.7
    x1, y1, z1 = 1.0, 1.0, 0.1
    x2, y2, z2 = 1.0 + 1e-6, 1.0, 0.1
    max_div = 0.0
    for _ in range(15000):
        x1, y1, z1 = rk4_step(x1, y1, z1, dt, c=5.7)
        x2, y2, z2 = rk4_step(x2, y2, z2, dt, c=5.7)
        max_div = max(max_div, math.sqrt((x1-x2)**2 + (y1-y2)**2 + (z1-z2)**2))
    assert max_div > 5.0, f"Chaos divergence too small: {max_div}"
    print(json.dumps({
        "status": "PASS",
        "dt": dt,
        "p1_clusters": k1, "p1_spread": round(spread_p1, 6), "p1_crossings": n1,
        "p2_clusters": k2, "p4_clusters": k4,
        "chaos_max_div": round(max_div, 3),
    }, indent=2))

if __name__ == "__main__":
    main()

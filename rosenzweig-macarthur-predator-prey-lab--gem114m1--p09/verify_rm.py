#!/usr/bin/env python3
"""Verify Rosenzweig-MacArthur (1963) Hopf bifurcation & Paradox of Enrichment."""
import math

# dx/dt = r*x*(1 - x/K) - c*x*y/(a + x)
# dy/dt = y*(e*c*x/(a + x) - d)
# Parameters: r=1.0, c=1.0, e=1.0, a=0.5, d=0.25 -> x* = a*d/(e*c - d) = 1/6, K_crit = a + 2*x* = 5/6 = 0.833333
def deriv(x, y, K, r=1.0, c=1.0, e=1.0, a=0.5, d=0.25):
    dx = r * x * (1.0 - x / K) - (c * x * y) / (a + x)
    dy = y * ((e * c * x) / (a + x) - d)
    return dx, dy

def simulate(K, dt=0.02, steps=12000):
    x, y = 0.3, 0.3
    xs, ys = [], []
    for i in range(steps):
        k1x, k1y = deriv(x, y, K)
        k2x, k2y = deriv(x + 0.5*dt*k1x, y + 0.5*dt*k1y, K)
        k3x, k3y = deriv(x + 0.5*dt*k2x, y + 0.5*dt*k2y, K)
        k4x, k4y = deriv(x + dt*k3x, y + dt*k3y, K)
        x += (dt/6.0)*(k1x + 2*k2x + 2*k3x + k4x)
        y += (dt/6.0)*(k1y + 2*k2y + 2*k3y + k4y)
        if i >= steps - 4000:
            xs.append(x); ys.append(y)
    return min(xs), max(xs), min(ys), max(ys)

if __name__ == "__main__":
    k_crit = 0.5 + 2.0 * (0.5 * 0.25 / (1.0 - 0.25))
    print(f"THEORETICAL K_CRIT = {k_crit:.6f}")
    for K in [0.6, 1.2, 2.0]:
        xlo, xhi, ylo, yhi = simulate(K)
        amp_x = xhi - xlo
        print(f"K={K}: x in [{xlo:.5f}, {xhi:.5f}] (amp={amp_x:.5f}), y in [{ylo:.5f}, {yhi:.5f}]")
        if K < k_crit:
            assert amp_x < 1e-4, f"Expected stable fixed point for K={K}"
        else:
            assert amp_x > 0.2, f"Expected limit cycle for K={K}"
    print("RM VERIFY PASS")

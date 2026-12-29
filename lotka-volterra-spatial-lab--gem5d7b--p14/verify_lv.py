#!/usr/bin/env python3
"""Numerical verification for P14: Lotka-Volterra Hamiltonian conservation & RM Hopf bifurcation."""
import json
import math
import sys

LV = {"alpha": 1.1, "beta": 0.4, "delta": 0.4, "gamma": 0.8}
RM = {"r": 1.0, "a": 1.0, "h": 0.5, "e": 0.6, "d": 0.35}


def deriv_lv(x, y):
    return (LV["alpha"] * x - LV["beta"] * x * y, LV["delta"] * x * y - LV["gamma"] * y)


def deriv_rm(x, y, K):
    resp = (RM["a"] * x * y) / (1.0 + RM["h"] * x)
    return (RM["r"] * x * (1.0 - x / K) - resp, RM["e"] * resp - RM["d"] * y)


def hamiltonian_lv(x, y):
    return LV["delta"] * x - LV["gamma"] * math.log(x) + LV["beta"] * y - LV["alpha"] * math.log(y)


def rk4(fn, x0, y0, dt, steps):
    x, y = x0, y0
    traj = [(x, y)]
    for _ in range(steps):
        k1x, k1y = fn(x, y)
        k2x, k2y = fn(x + 0.5 * dt * k1x, y + 0.5 * dt * k1y)
        k3x, k3y = fn(x + 0.5 * dt * k2x, y + 0.5 * dt * k2y)
        k4x, k4y = fn(x + dt * k3x, y + dt * k3y)
        x += (dt / 6.0) * (k1x + 2 * k2x + 2 * k3x + k4x)
        y += (dt / 6.0) * (k1y + 2 * k2y + 2 * k3y + k4y)
        traj.append((x, y))
    return traj


def main():
    lv_traj = rk4(deriv_lv, 1.5, 1.0, dt=0.02, steps=3000)
    h0 = hamiltonian_lv(1.5, 1.0)
    max_h_drift = max(abs(hamiltonian_lv(x, y) - h0) for x, y in lv_traj)

    x_star = RM["d"] / (RM["e"] * RM["a"] - RM["d"] * RM["h"])
    k_crit = (1.0 / RM["h"]) + 2.0 * x_star

    # Below Hopf threshold (K = 3.0 < k_crit): amplitude should decay
    sub_traj = rk4(lambda x, y: deriv_rm(x, y, 3.0), 1.5, 1.0, dt=0.02, steps=10000)
    sub_tail = [p[0] for p in sub_traj[-1500:]]
    sub_amp = max(sub_tail) - min(sub_tail)

    # Above Hopf threshold (K = 5.5 > k_crit): sustained limit cycle oscillation
    sup_traj = rk4(lambda x, y: deriv_rm(x, y, 5.5), 1.5, 1.0, dt=0.02, steps=10000)
    sup_tail = [p[0] for p in sup_traj[-1500:]]
    sup_amp = max(sup_tail) - min(sup_tail)

    assert max_h_drift < 1e-6, f"LV Hamiltonian drift too large: {max_h_drift}"
    assert abs(k_crit - 3.6470588235) < 1e-4, f"Unexpected k_crit: {k_crit}"
    assert sub_amp < 0.05, f"Expected damped spiral for K=3.0, got amp={sub_amp}"
    assert sup_amp > 2.0, f"Expected sustained limit cycle for K=5.5, got amp={sup_amp}"

    res = {
        "lv_h0": round(h0, 6),
        "lv_max_h_drift": max_h_drift,
        "rm_x_star": round(x_star, 6),
        "rm_k_crit": round(k_crit, 6),
        "rm_subcritical_amp_K3": round(sub_amp, 6),
        "rm_supercritical_amp_K5_5": round(sup_amp, 6),
        "status": "PASS",
    }
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

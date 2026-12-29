#!/usr/bin/env python3
"""Numerical verification for P14: FTCS CFL stability boundary & Crank-Nicolson O(dx^2 + dt^2) convergence."""
import json
import math
import sys


def exact(N: int, t: float):
    dx = 1.0 / N
    return [
        math.sin(math.pi * i * dx) * math.exp(-math.pi * math.pi * t)
        + 0.5 * math.sin(3 * math.pi * i * dx) * math.exp(-9 * math.pi * math.pi * t)
        if 0 < i < N else 0.0
        for i in range(N + 1)
    ]


def step_ftcs(u, r):
    N = len(u) - 1
    out = [0.0] * (N + 1)
    for i in range(1, N):
        out[i] = u[i] + r * (u[i - 1] - 2 * u[i] + u[i + 1])
    return out


def step_cn(u, r):
    N = len(u) - 1
    m = N - 1
    a, b, c = -0.5 * r, 1.0 + r, -0.5 * r
    rhs = [0.5 * r * u[i - 1] + (1.0 - r) * u[i] + 0.5 * r * u[i + 1] for i in range(1, N)]
    cp = [0.0] * m
    dp = [0.0] * m
    cp[0] = c / b
    dp[0] = rhs[0] / b
    for i in range(1, m):
        denom = b - a * cp[i - 1]
        cp[i] = c / denom
        dp[i] = (rhs[i] - a * dp[i - 1]) / denom
    out = [0.0] * (N + 1)
    out[N - 1] = dp[m - 1]
    for i in range(m - 2, -1, -1):
        out[i + 1] = dp[i] - cp[i] * out[i + 2]
    return out


def l2(a, b):
    dx = 1.0 / (len(a) - 1)
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)) * dx)


def main():
    # 1. Stability test at r=0.56 (above CFL 0.5) with 1e-3 Nyquist perturbation (models measurement/truncation noise)
    N = 40
    dx = 1.0 / N
    r_bad = 0.56
    steps = 60
    dt = r_bad * dx * dx
    base = exact(N, 0.0)
    u0 = [base[i] + (1e-3 * ((-1) ** i) if 0 < i < N else 0.0) for i in range(N + 1)]
    uF, uC = list(u0), list(u0)
    for _ in range(steps):
        uF = step_ftcs(uF, r_bad)
        uC = step_cn(uC, r_bad)
    uEx = exact(N, steps * dt)
    err_ftcs_bad = l2(uF, uEx)
    err_cn_bad = l2(uC, uEx)
    assert err_ftcs_bad > 10.0, f"Expected FTCS blowup at r=0.56, got {err_ftcs_bad}"
    assert err_cn_bad < 1e-2, f"Expected CN stability at r=0.56, got {err_cn_bad}"

    # 2. Second-order spatial+temporal convergence of CN (fixed dt/dx ratio)
    errs = []
    for n_grid in (20, 40, 80):
        d = 1.0 / n_grid
        t_final = 0.05
        n_steps = n_grid
        dt_g = t_final / n_steps
        r_g = dt_g / (d * d)
        u = exact(n_grid, 0.0)
        for _ in range(n_steps):
            u = step_cn(u, r_g)
        errs.append(l2(u, exact(n_grid, t_final)))
    order_1 = math.log2(errs[0] / errs[1])
    order_2 = math.log2(errs[1] / errs[2])
    assert order_2 > 1.9, f"Expected ~2nd order convergence for CN, got {order_2}"

    print(json.dumps({
        "ftcs_l2_at_r0_56": round(err_ftcs_bad, 3),
        "cn_l2_at_r0_56": round(err_cn_bad, 6),
        "cn_convergence_l2_N20_40_80": [round(e, 7) for e in errs],
        "cn_empirical_order": [round(order_1, 3), round(order_2, 3)],
        "status": "PASS",
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

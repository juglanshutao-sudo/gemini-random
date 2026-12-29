#!/usr/bin/env python3
"""Numerical verifier for Black-Scholes European Call vs Antithetic & Control Variate MC (V3)."""
import json
import math
import sys
import numpy as np


def bs_call(s0: float, k: float, r: float, sigma: float, t: float) -> float:
    d1 = (math.log(s0 / k) + (r + 0.5 * sigma * sigma) * t) / (sigma * math.sqrt(t))
    d2 = d1 - sigma * math.sqrt(t)
    nd1 = 0.5 * (1.0 + math.erf(d1 / math.sqrt(2.0)))
    nd2 = 0.5 * (1.0 + math.erf(d2 / math.sqrt(2.0)))
    return s0 * nd1 - k * math.exp(-r * t) * nd2


def main() -> int:
    s0, k, r, sigma, t = 100.0, 100.0, 0.05, 0.25, 1.0
    exact = bs_call(s0, k, r, sigma, t)
    rng = np.random.default_rng(20261230)
    n = 50000
    drift = (r - 0.5 * sigma * sigma) * t
    vol = sigma * math.sqrt(t)
    disc = math.exp(-r * t)

    # Disjoint pilot sample to estimate optimal control variate beta without in-sample bias
    z_pilot = rng.standard_normal(10000)
    st_pilot = s0 * np.exp(drift + vol * z_pilot)
    p_pilot = disc * np.maximum(st_pilot - k, 0.0)
    dst_pilot = disc * st_pilot
    beta = float(np.cov(p_pilot, dst_pilot, ddof=1)[0, 1] / np.var(dst_pilot, ddof=1))

    z = rng.standard_normal(n)
    st = s0 * np.exp(drift + vol * z)
    payoff = disc * np.maximum(st - k, 0.0)
    crude_mean = float(np.mean(payoff))
    crude_var = float(np.var(payoff, ddof=1))

    # Antithetic variates (N/2 pairs = N total paths)
    z_half = z[: n // 2]
    p_pos = disc * np.maximum(s0 * np.exp(drift + vol * z_half) - k, 0.0)
    p_neg = disc * np.maximum(s0 * np.exp(drift - vol * z_half) - k, 0.0)
    anti_pair = 0.5 * (p_pos + p_neg)
    anti_mean = float(np.mean(anti_pair))
    anti_var = float(np.var(anti_pair, ddof=1)) * 2.0  # per-path variance equivalent
    vrf_anti = crude_var / max(anti_var, 1e-12)

    # Control variate using discounted S_T (exact expectation = S0)
    disc_st = disc * st
    cv_payoff = payoff - beta * (disc_st - s0)
    cv_mean = float(np.mean(cv_payoff))
    cv_var = float(np.var(cv_payoff, ddof=1))
    vrf_cv = crude_var / max(cv_var, 1e-12)

    assert abs(crude_mean - exact) < 0.25, f"Crude error too high: {crude_mean} vs {exact}"
    assert abs(anti_mean - exact) < 0.15, f"Anti error too high: {anti_mean} vs {exact}"
    assert abs(cv_mean - exact) < 0.08, f"CV error too high: {cv_mean} vs {exact}"
    assert vrf_anti > 1.8, f"Expected Antithetic VRF > 1.8x (ATM theoretical ~2.1x), got {vrf_anti}"
    assert vrf_cv > 5.0, f"Expected Control Variate VRF > 5.0x, got {vrf_cv}"

    out = {
        "exact_bs_call": round(exact, 6),
        "crude_mc_mean": round(crude_mean, 6),
        "antithetic_mc_mean": round(anti_mean, 6),
        "control_variate_mc_mean": round(cv_mean, 6),
        "pilot_beta": round(beta, 6),
        "vrf_antithetic_vs_crude": round(vrf_anti, 2),
        "vrf_control_variate_vs_crude": round(vrf_cv, 2),
        "status": "PASS",
    }
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

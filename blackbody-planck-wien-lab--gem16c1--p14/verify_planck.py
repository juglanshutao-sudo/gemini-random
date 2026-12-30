#!/usr/bin/env python3
"""Numerical verification for P14: Planck Radiation Law, Wien Displacement & Stefan-Boltzmann Integral across 3 temperatures."""
import json, math

H = 6.62607015e-34
C = 2.99792458e8
KB = 1.380649e-23
SIGMA = 5.670374419e-8
WIEN_B = 2.897771955e-3

def planck_b(lam_m, T):
    x = (H * C) / (lam_m * KB * T)
    if x > 700:
        return 0.0
    return (2.0 * H * C * C) / (lam_m ** 5 * math.expm1(x))

def verify_temp(T):
    n_steps = 8000
    lo, hi = math.log(20e-9), math.log(300000e-9)
    du = (hi - lo) / n_steps
    total = 0.0
    for i in range(n_steps + 1):
        lam = math.exp(lo + i * du)
        w = 0.5 if (i == 0 or i == n_steps) else 1.0
        total += w * planck_b(lam, T) * lam * du
    flux_int = math.pi * total
    flux_exact = SIGMA * (T ** 4)
    rel_err = abs(flux_int - flux_exact) / flux_exact
    assert rel_err < 1e-4, f"T={T}K Stefan-Boltzmann rel_err too high: {rel_err}"
    return {"T_K": T, "wien_peak_nm": round((WIEN_B / T) * 1e9, 2), "rel_err": float(f"{rel_err:.2e}")}

def main():
    checks = [verify_temp(1500), verify_temp(5778), verify_temp(12000)]
    print(json.dumps({"status": "PASS", "checks": checks}, indent=2))

if __name__ == "__main__":
    main()

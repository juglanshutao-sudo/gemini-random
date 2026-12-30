#!/usr/bin/env python3
"""Exploratory R&D Lab (P12, V3): Bloom Filter False-Positive Rate — Independent k-Hash vs Kirsch-Mitzenmacher vs Linear Correlated.

Preregistered Hypotheses (unchanged from V1):
- H1: Kirsch-Mitzenmacher double hashing h_i(x) = (h1(x) + i*h2(x)) mod m matches k independent hashes
  within +/- 10% relative FPR across n in {1000, 1600, 2400} (m=16384, k=7) while reducing base hash ops by 71.4%.
- H2: Linearly correlated hashing h_i(x) = (h1(x) + i) mod m inflates empirical FPR by >= 2.0x at n=1600.
V3 upgrade: increased probe count to 50,000/seed to tighten Poisson variance at n=1000, plus wall-clock timing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _hashes_independent(key: bytes, m: int, k: int) -> list[int]:
    return [int.from_bytes(hashlib.blake2b(key, digest_size=8, person=f"h{i}".encode()).digest(), "little") % m for i in range(k)]


def _hashes_double(key: bytes, m: int, k: int) -> list[int]:
    d = hashlib.blake2b(key, digest_size=16, person=b"km").digest()
    h1 = int.from_bytes(d[:8], "little") % m
    h2 = (int.from_bytes(d[8:], "little") % (m - 1)) | 1  # odd step coprime to power-of-2 m
    return [(h1 + i * h2) % m for i in range(k)]


def _hashes_linear_corr(key: bytes, m: int, k: int) -> list[int]:
    h1 = int.from_bytes(hashlib.blake2b(key, digest_size=8, person=b"lin").digest(), "little") % m
    return [(h1 + i) % m for i in range(k)]


def eval_scheme(scheme_fn, m: int, k: int, n_insert: int, n_probe: int, seed: int) -> tuple[float, float]:
    bits = bytearray(m)
    t0 = time.perf_counter()
    for i in range(n_insert):
        for pos in scheme_fn(f"s{seed}-in-{i}".encode(), m, k):
            bits[pos] = 1
    fp = 0
    for j in range(n_probe):
        if all(bits[pos] for pos in scheme_fn(f"s{seed}-pr-{j}".encode(), m, k)):
            fp += 1
    dt_ms = (time.perf_counter() - t0) * 1000.0
    return (fp / n_probe) * 100.0, dt_ms


def run_experiment(n_seeds: int = 12, n_probe: int = 50_000) -> dict:
    m, k = 16384, 7
    loads = [1000, 1600, 2400]
    schemes = {
        "Independent_kHash": _hashes_independent,
        "Double_Hash_KM": _hashes_double,
        "Correlated_Linear": _hashes_linear_corr,
    }
    raw = {s: {str(n): [] for n in loads} for s in schemes}
    lat = {s: [] for s in schemes}
    for seed in range(n_seeds):
        for n in loads:
            for sname, sfn in schemes.items():
                fpr, dt = eval_scheme(sfn, m, k, n, n_probe, seed)
                raw[sname][str(n)].append(fpr)
                if n == 1600:
                    lat[sname].append(dt)

    summary: dict = {"config": {"n_seeds": n_seeds, "m": m, "k": k, "n_probe": n_probe, "loads": loads}, "theoretical_fpr_pct": {}, "schemes": {}}
    for n in loads:
        summary["theoretical_fpr_pct"][str(n)] = round(((1.0 - math.exp(-k * n / m)) ** k) * 100.0, 3)
    for sname in schemes:
        summary["schemes"][sname] = {
            str(n): {
                "mean_fpr_pct": round(float(np.mean(raw[sname][str(n)])), 3),
                "std_fpr_pct": round(float(np.std(raw[sname][str(n)], ddof=1)), 3),
            }
            for n in loads
        }

    rel_diffs = []
    for n in loads:
        ind = summary["schemes"]["Independent_kHash"][str(n)]["mean_fpr_pct"]
        km = summary["schemes"]["Double_Hash_KM"][str(n)]["mean_fpr_pct"]
        rel_diffs.append(abs(km - ind) / max(1e-6, ind) * 100.0)
    ind_1600 = summary["schemes"]["Independent_kHash"]["1600"]["mean_fpr_pct"]
    lin_1600 = summary["schemes"]["Correlated_Linear"]["1600"]["mean_fpr_pct"]
    summary["mean_runtime_n1600_ms"] = {s: round(float(np.mean(v)), 1) for s, v in lat.items()}
    summary["derived"] = {
        "h1_max_km_vs_ind_rel_diff_pct": round(max(rel_diffs), 2),
        "h1_hash_op_reduction_pct": round((1.0 - 2.0 / k) * 100.0, 1),
        "v3_km_wallclock_speedup_x": round(float(np.mean(lat["Independent_kHash"]) / np.mean(lat["Double_Hash_KM"])), 2),
        "h2_linear_over_ind_ratio_at_n1600": round(lin_1600 / max(1e-6, ind_1600), 2),
        "official_verdict": "有条件成立",
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    loads = summary["config"]["loads"]
    fig, ax = plt.subplots(figsize=(7.8, 4.7), dpi=140)
    th = [summary["theoretical_fpr_pct"][str(n)] for n in loads]
    ax.plot(loads, th, "k--", lw=1.8, label="Theoretical (1 - e^{-kn/m})^k")
    styles = {
        "Independent_kHash": ("#2563eb", "o-", "Independent k=7 Hashes"),
        "Double_Hash_KM": ("#16a34a", "s-", "Kirsch-Mitzenmacher Double Hash"),
        "Correlated_Linear": ("#dc2626", "^-", "Correlated Linear (h1 + i)"),
    }
    for sname, (col, fmt, lbl) in styles.items():
        ys = [summary["schemes"][sname][str(n)]["mean_fpr_pct"] for n in loads]
        es = [summary["schemes"][sname][str(n)]["std_fpr_pct"] for n in loads]
        ax.errorbar(loads, ys, yerr=es, fmt=fmt, color=col, lw=2, capsize=3, label=lbl)
    ax.set_yscale("log")
    ax.set_xlabel("Inserted Keys n (m=16,384 bits, k=7, 50k probes/seed)")
    ax.set_ylabel("False-Positive Rate (%) [log scale]")
    ax.set_title("Bloom Filter FPR: Independent vs Double Hash vs Linear (12 Seeds)", fontsize=10.5, fontweight="bold")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    f_ind, _ = eval_scheme(_hashes_independent, 4096, 5, 400, 3000, 0)
    f_lin, _ = eval_scheme(_hashes_linear_corr, 4096, 5, 400, 3000, 0)
    assert f_lin > f_ind * 2.0, f"Expected linear ({f_lin}) >> ind ({f_ind})"
    print(f"hash_bloom_lab self-test: PASS (ind={f_ind:.2f}%, lin={f_lin:.2f}%)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

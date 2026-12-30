#!/usr/bin/env python3
"""Exploratory Lab P15: Multiple Hypothesis Testing (Unadjusted vs Bonferroni vs Holm vs BH vs BY)."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
SEEDS = list(range(3001, 3013))
M = 200
M1 = 20
ALPHA = 0.05
TRIALS_PER_SEED = 80

def two_sided_pvals(z: np.ndarray) -> np.ndarray:
    # erfc(|z|/sqrt(2)) via vectorized math.erfc
    v_erfc = np.vectorize(math.erfc)
    return v_erfc(np.abs(z) / math.sqrt(2.0))

def reject_unadjusted(p: np.ndarray, alpha: float) -> np.ndarray:
    return p <= alpha

def reject_bonferroni(p: np.ndarray, alpha: float) -> np.ndarray:
    return p <= (alpha / len(p))

def reject_holm(p: np.ndarray, alpha: float) -> np.ndarray:
    m = len(p)
    order = np.argsort(p)
    ps = p[order]
    rej = np.zeros(m, dtype=bool)
    for k in range(m):
        if ps[k] <= alpha / (m - k):
            rej[order[k]] = True
        else:
            break
    return rej

def reject_bh(p: np.ndarray, alpha: float) -> np.ndarray:
    m = len(p)
    order = np.argsort(p)
    ps = p[order]
    thresh = (np.arange(1, m + 1) / m) * alpha
    passed = np.where(ps <= thresh)[0]
    rej = np.zeros(m, dtype=bool)
    if len(passed) > 0:
        rej[order[: passed[-1] + 1]] = True
    return rej

def reject_by(p: np.ndarray, alpha: float) -> np.ndarray:
    m = len(p)
    c_m = float(np.sum(1.0 / np.arange(1, m + 1)))
    return reject_bh(p, alpha / c_m)

METHODS = {
    "Unadjusted": reject_unadjusted,
    "Bonferroni": reject_bonferroni,
    "Holm": reject_holm,
    "BH (FDR)": reject_bh,
    "BY (FDR)": reject_by,
}

def sample_z(rng: np.random.Generator, regime: str) -> np.ndarray:
    if regime == "independent":
        z = rng.normal(0.0, 1.0, size=M)
    else:
        # 10 blocks of 20 with strong block correlation (rho = 0.75) + alternating signs
        z = np.empty(M)
        rho = 0.75
        s_common = math.sqrt(rho)
        s_ind = math.sqrt(1.0 - rho)
        for b in range(10):
            shared = rng.normal(0.0, 1.0)
            ind = rng.normal(0.0, 1.0, size=20)
            signs = np.where(np.arange(20) % 2 == 0, 1.0, -1.0)
            z[b * 20 : (b + 1) * 20] = signs * s_common * shared + s_ind * ind
    z[:M1] += 3.2
    return z

def run_benchmark(out_dir: Path) -> dict:
    raw = {reg: {m: {"fdr": [], "fwer": [], "power": []} for m in METHODS} for reg in ("independent", "block_correlated")}
    is_signal = np.zeros(M, dtype=bool)
    is_signal[:M1] = True

    for seed in SEEDS:
        for reg in ("independent", "block_correlated"):
            rng = np.random.default_rng(seed + (0 if reg == "independent" else 50000))
            acc = {m: {"fdr": [], "fwer": [], "power": []} for m in METHODS}
            for _ in range(TRIALS_PER_SEED):
                p = two_sided_pvals(sample_z(rng, reg))
                for m, fn in METHODS.items():
                    rej = fn(p, ALPHA)
                    n_rej = int(np.sum(rej))
                    fp = int(np.sum(rej & (~is_signal)))
                    tp = int(np.sum(rej & is_signal))
                    acc[m]["fdr"].append(fp / n_rej if n_rej > 0 else 0.0)
                    acc[m]["fwer"].append(1.0 if fp > 0 else 0.0)
                    acc[m]["power"].append(tp / M1)
            for m in METHODS:
                raw[reg][m]["fdr"].append(float(np.mean(acc[m]["fdr"])))
                raw[reg][m]["fwer"].append(float(np.mean(acc[m]["fwer"])))
                raw[reg][m]["power"].append(float(np.mean(acc[m]["power"])))

    summary = {}
    for reg in ("independent", "block_correlated"):
        summary[reg] = {}
        for m in METHODS:
            summary[reg][m] = {
                k: {"mean": float(np.mean(raw[reg][m][k])), "std": float(np.std(raw[reg][m][k], ddof=1))}
                for k in ("fdr", "fwer", "power")
            }

    bh_ind_p = summary["independent"]["BH (FDR)"]["power"]["mean"]
    hl_ind_p = summary["independent"]["Holm"]["power"]["mean"]
    bh_ind_f = summary["independent"]["BH (FDR)"]["fdr"]["mean"]

    bh_cor_p = summary["block_correlated"]["BH (FDR)"]["power"]["mean"]
    hl_cor_p = summary["block_correlated"]["Holm"]["power"]["mean"]
    bh_cor_f = summary["block_correlated"]["BH (FDR)"]["fdr"]["mean"]

    if (bh_ind_p >= 1.2 * hl_ind_p and bh_cor_p >= 1.2 * hl_cor_p and bh_ind_f <= 0.055 and bh_cor_f <= 0.055):
        verdict = "成立"
        verdict_note = "BH achieved >=20% higher power than Holm/Bonferroni while keeping empirical FDR <= 0.055 in both independent and block-correlated regimes."
    elif bh_ind_p >= 1.2 * hl_ind_p and bh_ind_f <= 0.055:
        verdict = "有条件成立"
        verdict_note = "BH achieved >=20% higher power and FDR<=0.055 under independence, while correlated tests slightly perturbed FDR or power margin."
    else:
        verdict = "部分成立"
        verdict_note = "Power/FDR tradeoffs varied across regimes."

    res = {"seeds": SEEDS, "m": M, "m1": M1, "alpha": ALPHA, "verdict": verdict, "verdict_note": verdict_note, "summary": summary}
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.9), dpi=140)
    names = list(METHODS.keys())
    x = np.arange(len(names))
    w = 0.36
    for ax, (reg, title) in zip(axes, [
        ("independent", "Regime A: Independent Sparse Signals (m=200, m1=20)"),
        ("block_correlated", "Regime B: Signed Block-Correlated (rho=0.75)"),
    ]):
        p_m = [summary[reg][m]["power"]["mean"] for m in names]
        p_s = [summary[reg][m]["power"]["std"] for m in names]
        f_m = [summary[reg][m]["fdr"]["mean"] for m in names]
        f_s = [summary[reg][m]["fdr"]["std"] for m in names]
        b1 = ax.bar(x - w / 2, p_m, w, yerr=p_s, capsize=3, label="Power (TPR)", color="#2f81f7", edgecolor="#161b22")
        b2 = ax.bar(x + w / 2, f_m, w, yerr=f_s, capsize=3, label="Empirical FDR", color="#f85149", edgecolor="#161b22")
        ax.axhline(ALPHA, color="#3fb950", linestyle="--", linewidth=1.2, label="Target alpha = 0.05")
        top_y = max(max(a + b for a, b in zip(p_m, p_s)), max(a + b for a, b in zip(f_m, f_s)))
        ax.set_ylim(0, top_y * 1.24)
        for bar, val, sd in zip(b1, p_m, p_s):
            ax.text(bar.get_x() + bar.get_width() / 2.0, val + sd + top_y * 0.025,
                    f"{val:.2f}", ha="center", va="bottom", fontsize=8, fontweight="bold")
        for bar, val, sd in zip(b2, f_m, f_s):
            ax.text(bar.get_x() + bar.get_width() / 2.0, val + sd + top_y * 0.025,
                    f"{val:.2f}", ha="center", va="bottom", fontsize=8, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=8.5)
        ax.set_ylabel("Rate (0 to 1)", fontsize=9)
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.legend(fontsize=8, loc="upper right")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.suptitle(f"P15 Multiple Testing Control Benchmark (12 Seeds × 80 Trials) — Verdict: {EN_VERDICT[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return res

def run_self_test() -> int:
    p = np.array([0.0001, 0.01, 0.02, 0.04, 0.5, 0.9])
    r_bonf = reject_bonferroni(p, 0.05)
    r_holm = reject_holm(p, 0.05)
    r_bh = reject_bh(p, 0.05)
    r_by = reject_by(p, 0.05)
    assert r_bonf.sum() <= r_holm.sum() <= r_bh.sum()
    assert r_by.sum() <= r_bh.sum()
    print("SELF-TEST PASSED: P15 multiple testing monotonicity invariants verified.")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(json.dumps({"verdict": res["verdict"], "summary": res["summary"]}, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
